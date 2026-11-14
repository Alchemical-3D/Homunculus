<div align="center">

# 🧠 Homunculus Add-On & Skill Memory Integration Playbook (`MEMORY_SDK_V1`)

**How Consumer Skills (`Ring 1`) & Drop-In Add-Ons (`Ring 2`) Exploit Multi-Lens Project Memory Without Touching the `Ring 0` Kernel**

[**🧩 Community SDK Home**](README.md) • [**🦴 Add-On Skeleton**](addon_skeleton/SKILL.md) • [**📟 Command Deck**](../../docs/Commands_and_Prompts_Reference.md) • [**🗂️ Memory Guide**](../../docs/Memory_Setup_README.md) • [**🛡️ Data Safety**](../../docs/Developer_Data_Safety_Guidelines.md)

</div>

---

> [!IMPORTANT]
> **Why `memory_gateway.py` Exists (`Rigid Kernel Shield + Wide-Open Context Platform`)**:
> Homunculus separates the **sealed `Ring 0` Memory Engine** ([`sync_memory.py`](../../skills/project-memory/scripts/sync_memory.py), locked `0444` under [`kernel_seal.json`](../../scripts/homunculus_paths.py)) from **User-Space Extensions** (`Ring 1` consumer skills in `skills/*` and `Ring 2` side-loaded add-ons in `addons/*`).
> Instead of importing `sync_memory.py` or hand-editing Markdown files inside `<memory_root>/`, extensions call [`scripts/memory_gateway.py`](../../scripts/memory_gateway.py) (`MEMORY_SDK_V1`). You get **rich, multi-dimensional project context in a single call**, **O(1) coordinate hydration**, and **transactional, claim-verified writes**—while `Ring 0` remains mathematically immune to accidental breakage.

---

## 1. Architecture: The `3-Ring` Privilege Boundary & `MEMORY_SDK_V1`

Homunculus partitions its codebase into three privilege rings enforced by [`homunculus_paths.py`](../../scripts/homunculus_paths.py) and [`audit_skill_hygiene.py`](../../skills/skill-architect/scripts/audit_skill_hygiene.py):

| Ring | Scope | File Mode & Mutation Rule | Memory Access Contract |
| :--- | :--- | :--- | :--- |
| **`Ring 0` *(Kernel)*** | `rules/`, `scripts/`, `templates/{hooks,memory}`, and `skills/{project-memory,claim-verification,engineering-sandbox,pre-commit-gate,skill-architect,subagent-orchestrator}` | Sealed `0444` / `0555` via `kernel_seal.json`. Mutated **only** during a dedicated **`sudo:`** session (`--sudo-unlock` $\rightarrow$ `--sudo-seal`). | Owns `sync_memory.py` and exposes `scripts/memory_gateway.py`. |
| **`Ring 1` *(Consumer Skills)*** | `skills/{teach-me,visual-studio,doc-and-card-studio}` and any custom user skill added to `skills/<name>/` | Unlocked selectively via `--unlock-scope <skill>` (`--lock-scope <skill>` when finished). | Calls `scripts/memory_gateway.py` (CLI or `import memory_gateway`). |
| **`Ring 2` *(Drop-In Add-Ons)*** | `addons/<addon-name>/` (e.g., `hardware-cad-inspector`, `author-voice-cadence`, custom add-ons) | Unlocked selectively via `--unlock-scope <addon>` (`--lock-scope <addon>` when finished). | Calls `scripts/memory_gateway.py` (CLI or `import memory_gateway`). |

### Why Direct `sync_memory.py` Imports Are Blocked (`[BYPASSED_MEMORY_GATEWAY]`)
- `audit_skill_hygiene.py --strict-structure` parses the Python AST of every `Ring 1` and `Ring 2` script and fails closed (`[BYPASSED_MEMORY_GATEWAY]`) if an extension imports `sync_memory` directly or opens `<memory_root>/{Projects,Tasks,Directory,Standards_and_Specs}/` in write/append mode.
- `homunculus_paths.py` simultaneously blocks unlocking `Ring 0` while any `Ring 1` or `Ring 2` module is unlocked or dirty (`[SPLASH_EXPOSURE_BLOCKED]`). When you build or iterate on an add-on, `Ring 0` stays locked and untouched.

---

## 2. Multi-Dimensional Context Engine (`context-pack` / `get_context_pack`)

Memory integration in Homunculus is **not** a narrow keyword search box. When an add-on or skill activates, a single `context-pack` call assembles a structured, multi-lens engineering briefing via `load_entity_context_fabric` with automatic compartment and entity isolation.

### 2.1 The `6` Context Lenses (`5` Core + `1` Companion Topology Lens)

Pass `--lenses auto` (recommended) to let `memory_gateway.py` select lenses from `--intent`, `--domain`, and `--files`, or pass an explicit comma-separated subset:

| Lens Name | What It Delivers to Your Add-On | Primary Backing Surface |
| :--- | :--- | :--- |
| **`envelope`** | `project`, `entity`, `compartment` (`private`, `public`, `cleanroom`), `project_type`, `repo_path`, `git_head_sha`, `station_mode`, **pre-verified `authoritative_sources` list** (for `verify_claims.py --sources`), `quarantine_rel` / `quarantine_dir` (`Projects/<Project>/Quarantine/`), and `open_tbd_summary`. | `<Project>.md` frontmatter, `Projects/<Project>/Quarantine/`, repo state |
| **`architecture`** | Core engineering concept, active H2 architectural section summaries with `#Lstart-Lend` spans, and directory layout pointers (`0` blind `ls`/`find` scans needed). | `<Project>.md`, `Directory/<Entity>_Directory.md` |
| **`telemetry`** | Structured hardware/CAD bounding envelopes (`X × Y × Z mm`), firmware `.cfg` pinout summaries, clean BOM rows, software entrypoint/CLI/schema tables, and active `Projects/<P>/Extensions/*.md` add-on slots. | `<Project>_Hardware.md`, `<Project>_Software.md`, `Extensions/*.md` |
| **`standards`** | Applicable engineering standards, calibration profiles, and voice/brand specs—**automatically filtered by `compartment` and `entity`** so `private` personal notes never leak into `public` or `cleanroom` runs (`COMPARTMENT_ELEVATION_BLOCKED`). | `Standards_and_Specs/*.md` |
| **`guardrails`** | Pinned `TIER0` project laws, `SUBSYSTEM-INVARIANTS` (`Must-Keep` / `Retired Bloat`), relevant `TIER2`–`TIER4` root-cause capsules, procedural playbooks, and same-`entity:` sibling inheritance (`0` `TIER5` retired noise). | `<Project>_Lessons_Learned.md`, `<Project>_Playbooks.md` |
| **`companions`** | Same-`entity:` sibling projects and shared hardware/software interfaces when cross-project context applies (`0` cross-customer `entity:` bleed). | `Directory/<Entity>_Directory.md`, entity fabric |

### 2.2 Depth Budgets (`--depth radar | standard | deep`)
- **`radar`**: Ultra-compact 1-line capsules and `#Lstart-Lend` coordinate pointers—ideal for lightweight routing or subagent dispatch headers.
- **`standard`** *(default)*: Balanced multi-lens pack with active invariants, matching telemetry rows, and top guardrail capsules.
- **`deep`**: Expanded architectural sections, full `TIER0` law hydration, and extended telemetry tables for deep design reviews or technical authoring.

### 2.3 Domain Recipes Across `5` Extension Archetypes

#### A. Mechanical / Hardware CAD Add-On (`--domain mechanical`)
Pulls CAD outer envelopes, STEP-STL parity status, clean BOM rows, and mechanical tolerances without scraping `.step`/`.stl` files ad-hoc:
```bash
python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py context-pack \
  --memory-root ./memory --project "Motion_Stage" \
  --domain mechanical --intent "carriage mount envelope and bearing clearances" \
  --files "cad/carriage_mount.step,BOM.md" --json
```

#### B. Firmware / Embedded / Pinout Add-On (`--domain firmware`)
Surfaces MCU pin assignments, bus mappings, sensor configs, and thermal/electrical lessons learned:
```bash
python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py context-pack \
  --memory-root ./memory --project "Motion_Stage" \
  --domain firmware --intent "stepper UART pinout and endstop pullup config" \
  --files "firmware/printer.cfg" --json
```

#### C. Software / AST / API Add-On (`--domain software`)
Surfaces CLI/API contracts, `SUBSYSTEM-INVARIANTS`, coupled 1-hop scripts, and active test suites before modifying or auditing code:
```bash
python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py context-pack \
  --memory-root ./memory --project "CLI_Service" \
  --domain software --intent "request router schema validation" \
  --files "src/router.py" --depth standard --json
```

#### D. Documentation, BOM & Claim-Verification Add-On (`--domain docs` / `teach-me`)
Notice how `envelope.authoritative_sources` gives your add-on the exact, quarantine-clean `--sources` paths to pass straight into `verify_claims.py`, even when `--project general` is used (`repo-less` conceptual study):
```bash
python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py context-pack \
  --memory-root ./memory --project "Motion_Stage" \
  --domain docs --intent "assembly guide fastener callouts" --depth deep --json
```

#### E. Editorial & Author-Voice Add-On (`--domain voice`)
Loads verified voice/style standards from `Standards_and_Specs/` when operating in a `private` compartment, and automatically omits private voice corpora if invoked inside a `cleanroom` client engagement:
```bash
python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py context-pack \
  --memory-root ./memory --project "CLI_Service" \
  --domain voice --intent "release devlog tone and formatting" --lenses envelope,standards,guardrails --json
```

---

## 3. O(1) Coordinate Hydration (`hydrate` / `hydrate_items`)

`context-pack` keeps your active context lean by returning compact summaries alongside exact coordinate IDs. Whenever your add-on needs the full verbatim slice for specific items, call `hydrate` in **O(1)** time (backed by SHA-pinned byte/line spans—zero full-vault re-scans):

| Coordinate Scheme | Example `--items` Token | What `hydrate` Returns |
| :--- | :--- | :--- |
| **Lesson / ADR ID** | `LL-01` or `ADR-01` | Verbatim `Symptom`, `Root Cause`, `Guardrail`, and `Anchor` slice from active or archived lessons. |
| **Playbook ID** | `PB-01` | Verbatim `Trigger`, `Ordered Execution Procedure`, and `Verification Gate` from `<Project>_Playbooks.md`. |
| **Standard / Spec** | `Standard:Cabling_Spec` *(or `Standard:Cabling_Spec#shielding`)* | Full standard note (or targeted `#heading-slug` section) after verifying entity and compartment clearance. |
| **Project Hub Section** | `Hub:specs` *(or `concept`, `inventory`, `hazards`, `architecture`, `tbd`, `handoff`)* | Targeted H2 section slice from `Projects/<Project>/<Project>.md`. |
| **Hardware Item** | `Hardware:carriage_mount` *(or `.cfg` section key)* | Matching CAD part envelope, bore histogram, `.cfg` pin table, or BOM rows from `<Project>_Hardware.md`. |
| **Software Module** | `Software:<script>` | Matching module entrypoint, CLI flags, and contract metadata from `<Project>_Software.md`. |
| **Extension Slot** | `Extension:rf-link-budget` | Full `<!-- AUTO-EXT:rf-link-budget:START/END -->` payload from `Projects/<P>/Extensions/`. |

```bash
python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py hydrate \
  --memory-root ./memory --project "Motion_Stage" \
  --items "Hub:specs,Hardware:carriage_mount,Standard:Fastener_Torque_Spec" --json
```

---

## 4. Validated Transactional Write Bus (`6` Safe Mutation Doors)

Add-ons never write raw files into `<memory_root>/` directly. Instead, `memory_gateway.py` provides six transactional primitives that enforce atomic temp-file swaps, entity firewalls (`CROSS_ENTITY_CONTAMINATION`), path-traversal blocks (`PATH_TRAVERSAL_BLOCKED`), and `verify_claims.py` truth checks:

1. **Isolated Sidecar Staging (`staging-dir` / `resolve_staging_dir`)**:
   - Returns a non-consumed workspace sidecar directory **outside** `<memory_root>/` (`study_briefs/` for `teach-me`, `corpus_inbox/` for `author-voice-cadence`, or `addon_staging/<addon_id>/` for custom add-ons).
   - Unfinished drafts and raw corpora in `addon_staging/` are automatically rejected as ground-truth `--sources` by `verify_claims.py` and ignored by memory recall indexes—zero self-referential poisoning.
2. **Claim-Verified Document Promotion (`promote-doc` / `promote_document`)**:
   - Runs `verify_claims.py` in a clean subprocess against authoritative sources (`0` unbacked claims and `0` open abstention markers via `--fail-on-tbd`), stamps `VRF-<12hex>`, strips temporary staging banners, and atomically writes to `project-extension` (`Projects/<P>/Extensions/`), `project-doc`, `lessons-learned`, or `playbook`.
   - Note: `Standards_and_Specs/` is governance-sealed (`0444`); add-ons promote domain artifacts to `project-extension` or `playbook` in User Space, while `0444` governance changes require `sudo:`.
3. **Dedicated Add-On Extension Slots (`upsert-extension-slot` / `upsert_extension_slot`)**:
   - Gives every add-on its own namespaced file `Projects/<Project>/Extensions/<Project>_<Addon>.md` wrapped in `<!-- AUTO-EXT:<addon_id>:START/END -->` markers without ever modifying `<Project>.md` or core schemas.
   - Defaults to `authoritative: false`; setting `--authoritative` requires passing a verified `--vrf-receipt VRF-...` or `--telemetry-sha256 <digest>`.
4. **Root-Cause Lessons & Procedural Playbooks (`record-lesson`, `reinforce-lesson`, `record-playbook`)**:
   - Transactionally logs `TIER2`–`TIER4` lessons and playbooks with automatic `Cosine` near-duplicate consolidation (`TIER0` law changes and `TIER5` retirements remain `sudo:`-only).
5. **Deduplicated Follow-Up Task Queuing (`queue-task` / `queue_task`)**:
   - Appends a single-line `- [ ]` task under `<Project>` inside `Tasks/<Entity>_Tasks.md` (with automatic case-insensitive deduplication and rollup refresh) without touching checkboxes in `<Project>.md`.
6. **Per-Project Quarantine Holding Notes (`quarantine-note` / `upsert_quarantine_note`)**:
   - Atomically writes `Projects/<Project>/Quarantine/<Note>.md` with canonical `QUARANTINE_NOTE_V1` frontmatter (`quarantine: true`, `authoritative: false`) and `[QUARANTINED — DO NOT CITE AS FACT]`. Top-level `<memory_root>/Quarantine/` does not exist (`PROJECT_REQUIRED_FOR_QUARANTINE`).

---

## 5. Dual Integration Patterns: Python SDK vs. `--json` CLI

### Pattern A: In-Process Python SDK (`100%` Stdlib + Standalone `--prefer-copy` Safe)

When `build_adapters.py --prefer-copy` or `--package-cowork-zips` exports a skill/add-on into a standalone workspace, it automatically co-bundles both `homunculus_paths.py` and `memory_gateway.py` into `<skill>/scripts/`. Use this import boilerplate inside your add-on's Python script under `addons/`:

```python
from pathlib import Path
import sys

_SCRIPT_DIR = Path(__file__).resolve().parent
for _cand in (_SCRIPT_DIR, _SCRIPT_DIR.parents[2] / "scripts"):
    if (_cand / "memory_gateway.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break

import memory_gateway  # MEMORY_SDK_V1


def run_addon_pass(project_name: str, repo_dir: Path, memory_dir: Path) -> dict:
    # 1. Pull multi-lens proactive context in one call
    pack = memory_gateway.get_context_pack(
        project=project_name,
        intent="RF link budget and connector loss check",
        domain="electrical",
        lenses="auto",
        depth="standard",
        memory_root=memory_dir,
    )

    # 2. Stage intermediate artifacts outside <memory_root>/
    stage = memory_gateway.resolve_staging_dir("rf-link-budget", memory_root=memory_dir)
    draft_path = Path(stage["staging_dir"]) / "rf_budget_report.md"
    draft_path.write_text("# RF Budget Summary\n\nAll connectors verified.\n", encoding="utf-8")

    # 3. Persist structured add-on telemetry into Projects/<P>/Extensions/
    slot_res = memory_gateway.upsert_extension_slot(
        project_name,
        "rf-link-budget",
        "| Metric | Status |\n| :--- | :--- |\n| Margin | Verified |\n",
        domain_tags=["electrical"],
        memory_root=memory_dir,
    )
    return {"context_status": pack["status"], "extension_rel": slot_res["extension_rel"]}
```

> [!TIP]
> **Hardware CAD Manifests (`upsert-hardware-manifest`)**:
> Built-in hardware inspectors such as [`inspect_hardware_ecosystem.py`](../../addons/hardware-cad-inspector/scripts/inspect_hardware_ecosystem.py) (`--sync-manifest`) route `<Project>_Hardware.md` updates through `memory_gateway.upsert_hardware_manifest(...)` rather than writing into `Projects/<Project>/` directly. Custom domain add-ons should target `upsert_extension_slot(...)` so each add-on owns an isolated `Extensions/<Project>_<Addon>.md` file.

### Pattern B: Language-Agnostic CLI (`--json`) for Prompt-Only Skills & Shell Tools

Prompt-driven `SKILL.md` workflows and non-Python tools invoke `memory_gateway.py` with `--json`:

```bash
# 1. Resolve isolated staging directory outside <memory_root>/:
STAGE_DIR="$(python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py staging-dir \
  --memory-root ./memory --addon my-custom-addon)"

# 2. Promote a verified Markdown deliverable into Projects/<Project>/Extensions/:
python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py promote-doc \
  --memory-root ./memory --project "Motion_Stage" \
  --doc "${STAGE_DIR}/tolerance_summary.md" \
  --target project-extension --name "Tolerance_Summary" \
  --sources ./BOM.md ./memory/Projects/Motion_Stage/Motion_Stage_Hardware.md --json

# 3. Queue a deduplicated engineering follow-up task:
python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py queue-task \
  --memory-root ./memory --project "Motion_Stage" \
  --task "Verify thermal expansion clearance on carriage_mount" --json

# 4. Write an unverified quarantine holding note inside Projects/<Project>/Quarantine/:
python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py quarantine-note \
  --memory-root ./memory --project "Motion_Stage" --name "vendor_quote_draft" \
  --reason "Unverified datasheet" --body "Draft vendor specs pending measurement." --json
```

---

## 6. Verification Checklist & Requesting New Kernel Features (`[KERNEL-RFC]`)

Before shipping or promoting a new `Ring 1` skill or `Ring 2` add-on:

1. **Scope Unlock Only Your Module**:
   ```bash
   python3 <HOMUNCULUS_ROOT>/scripts/homunculus_paths.py --unlock-scope <your-addon-name>
   # ... build and test your add-on ...
   python3 <HOMUNCULUS_ROOT>/scripts/homunculus_paths.py --lock-scope <your-addon-name>
   ```
2. **Run Deterministic Hygiene & Gateway AST Compliance**:
   ```bash
   python3 <HOMUNCULUS_ROOT>/skills/skill-architect/scripts/audit_skill_hygiene.py \
     --audit --strict-structure --target-skill <your-addon-name>
   ```
   Confirm `0` `[LOAD-BEARING DEFECT]` items and `0` `[BYPASSED_MEMORY_GATEWAY]` violations.
3. **Rehearse in an Isolated Copy-on-Write Sandbox (`engineering-sandbox`)**:
   ```bash
   python3 <HOMUNCULUS_ROOT>/skills/engineering-sandbox/scripts/sandbox_runner.py \
     --mode dry-run --target-dir . \
     --cmd "python3 addons/<your-addon-name>/scripts/<your_script>.py --help"
   ```
4. **What If Your Add-On Genuinely Needs a New `Ring 0` Gateway Capability? (`Zero Self-Modification`)**:
   - **Never** unlock or patch `sync_memory.py`, `memory_gateway.py`, or `verify_claims.py` mid-task while building an add-on.
   - Instead, finish or lock your add-on cleanly (`--lock-scope <your-addon-name>`), queue a `[KERNEL-RFC]` follow-up via `memory_gateway.py queue-task --project <Project> --task "[KERNEL-RFC] Describe needed gateway lens or write primitive"`, and let the maintainer review and implement the kernel change in a separate, accountable **`sudo:`** session ([`skill-architect`](../../skills/skill-architect/SKILL.md)).
