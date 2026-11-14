---
name: project-memory
description: Dual-Mode Engineering Memory (`Headless` Markdown + `Obsidian` Vault) manager and templatizing skill. Activate on Turn 1 whenever the user queries, onboards, audits, or updates any project, task umbrella, lesson learned, quarantine note, or deliverable template across `<memory_root>/`.
---

# Skill: Dual-Mode Project Memory & Templatization (`project-memory`)

Refer to [`Memory_Setup_README.md`](../../docs/Memory_Setup_README.md) for directory layout and Zero-Script AI fallback instructions.

---

## 1. Pre-Flight Foundation Checks

Before reading or mutating project files or memory notes, verify:
1. **Memory Root Resolution**: Locate `<memory_root>` via `.homunculus.json` (`memory_dir`), `--memory-root`, or `./memory` / `./vault`. If no memory root exists and the user requests project memory onboarding, initialize it via [`sync_memory.py`](scripts/sync_memory.py) (`--init-memory`) or native file writes from [`templates/memory/`](../../templates/memory/).
2. **Turn-1 Read-Only Triage vs. Active Project Kickstart**:
   - **Read-Only Portfolio / Task Triage (`0` `run_command` Prompts)**: When listing open tasks, checkpoints, or status across projects without mutating files, execute **1 parallel `read_file` batch** on `.homunculus.json`, `<memory_root>/Directory/Directory_Index.md`, and the relevant `<memory_root>/Tasks/<Entity>_Tasks.md` (`AUTO-ROLLUP` compiles live checkpoints, open task/#L anchors, `[TBD]` counts, and latest handoff pulses at write-time).
   - **Active Project Work / Audit (`--kickstart`)**: Once a target `<Project>` is selected, read `<memory_root>/AGENTS.md` (when present), `Projects/<Project>/<Project>.md` (plus `<Project>_Lessons_Learned.md` / `Profile/Decision_Profile.md` when modifying or auditing), and `Directory/<Entity>_Directory.md` (`0` `ls`/`find` scans), and run `sync_memory.py --memory-root <memory_root> --project <Project> --kickstart` before mutating files (if `[STATION_REANCHORED]`, run `--rebind-station [--dry-run]`).
3. **Peer-Entity / Multi-Customer Firewall**: Check the `entity:` key inside `<Project>.md` frontmatter and enforce `CROSS_ENTITY_CONTAMINATION` isolation across `Projects/<Other>/`, `Tasks/<Other>_Tasks.md`, and `Directory/<Other>_Directory.md` whenever `entity:` values differ.

---

## 2. Core Workflows & Separate Telemetry Functions

### Workflow A: Initialize Memory Root or Onboard a Project (`--init-memory` / `--init-project`)
1. Run [`sync_memory.py`](scripts/sync_memory.py) to scaffold the memory root or onboard a project using the canonical templates in [`templates/memory/`](../../templates/memory/):
   ```bash
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> \
     --init-project <Project> \
     --repo-path <repo_path> \
     --type <hardware|software|hybrid> \
     --entity "<Client_or_Org>" \
     --compartment <private|public|cleanroom>
   ```
2. **Sparse Local Overrides & Lazy Deliverable Templates (`--eject-templates` / `--create-project-template`)**:
   - `<memory_root>/Templates/` stays sparse by default (holding only local overrides or `Color_Palettes/*.md`) so canonical `Homunculus/templates/memory/` upgrades are never shadowed; pass `--eject-templates` during `--init-memory` only when intentionally customizing root templates locally.
   - `Projects/<Project>/Templates/` is created **on demand only** when the user asks to save a recurring project deliverable template (`--project <Project> --create-project-template <Name>`).

### Workflow B: Separate Domain Telemetry Synchronization (`--sync-hardware` vs. `--sync-software`)
Never use a monolithic parser for unrelated domains. Invoke the specific telemetry function matching the project's `project_type`:
1. **Hardware Telemetry (`sync_hardware_telemetry` $\rightarrow$ `<Project>_Hardware.md`)**:
   ```bash
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --sync-hardware
   ```
   Indexes `.step`/`.stl`/`.3mf` bounding boxes, bore features, and `.cfg`/`.kicad_pcb` hardware parameters.
2. **Software Telemetry (`sync_software_telemetry` $\rightarrow$ `<Project>_Software.md`)**:
   ```bash
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --sync-software
   ```
   Indexes runtime entrypoints, CLI flags (`argparse`/commands), JSON/YAML schemas, and test suite receipts.
3. **Single-Project, Batch `AUTO-TREE` & `Directory/` Tree Refresh (`--sync-tree` / `--sync-trees` / `--sync-directory`)**:
   ```bash
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --sync-tree
   # Or batch-refresh all indexed project AUTO-TREEs + Directory/ box trees at pre-commit-gate wrap-up:
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --sync-trees
   ```

### Workflow C: Quarantine Zone & Lessons Learned Management
1. **Quarantine Holding Zone (`## Quarantine Zone` & `Projects/<Project>/Quarantine/`)**:
   - Store all unverified scratch notes, preliminary vendor quotes, and unresolved `[TBD: ...]` items inside `<Project>.md`'s `<!-- QUARANTINE-ZONE:START -->` block or inside `Projects/<Project>/Quarantine/`, and query the workspace-wide open `[TBD]` / `[CONFLICT]` rollup anytime via `--tbd-ledger [--umbrella <Entity>]`.
   - Treat all quarantined content as `[QUARANTINED — DO NOT CITE AS FACT]`. Only promote an item out of Quarantine after verifying it via `verify_claims.py` (`claim-verification`) against primary source telemetry.
2. **Lessons Learned, Procedural Playbooks, `TIER0`–`TIER5` Gravity & Sectional Rebuild Blueprints (`<Project>_Lessons_Learned.md` & `<Project>_Playbooks.md`)**:
   - Maintain two structured sections in `<Project>_Lessons_Learned.md` plus portable procedural workflows (`PB-xx`) in `<Project>_Playbooks.md` (`authoritative: false`):
     1. **`Subsystem Rebuild & Invariant Matrix` (`<!-- SUBSYSTEM-INVARIANTS:START/END -->`)**: Lists `Must-Keep Invariants (Chesterton's Fence)` alongside `Retired Bloat / Anti-Patterns (Never Re-Add)` per module or assembly so sectional rebuilds and Pre-Mutation Advisories never re-introduce retired bugs or strip load-bearing guards. Before modifying any script or module, run `--preflight <script.py>` (which derives module `--scope`, combines `scripts/script_contracts.json`, `SUBSYSTEM-INVARIANTS`, and Top-K radar capsules under a `<= 12,000`-char cold-load ceiling, and records `.cache/preflight_state.json`), `--recall "<query>" [--scope <kind:name>]` (`<= 7,200`-char packet ceiling; `100%` non-numeric semantic & identifier recall across local and same-`entity:` sibling projects, with `0%` cross-entity bleed and `[SCOPE_SUPPRESSED: N]` isolation), or `--invariants [<subsystem_query>]` (and never read `> 30` lines of `0444` `Archive/*_Lessons_Archive.md` directly—use `--lesson-id LL-xxx` or `--playbook-id PB-xxx`):
        ```bash
        python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
          --memory-root <memory_root> --project <Project> --preflight <script.py> [--scope <kind:name>]
        python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
          --memory-root <memory_root> --project <Project> --recall "<query>" [--scope <kind:name>] [--top-k 3]
        python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
          --memory-root <memory_root> --project <Project> --lesson-id LL-xxx [--playbook-id PB-xxx]
        ```
     2. **Chronological Post-Mortem, ADR & Procedural Playbook Ledger (`LL-xx` / `ADR-xx` / `PB-xx`)**: Record every root-cause post-mortem (`LL-xx`) and Architectural Decision Record (`ADR-xx`) immediately after sandbox or bug diagnosis via `--add-lesson [--tier TIER0..TIER5] [--scope <kind:name>]` (which checks `Cosine >= 0.72` pre-write deduplication before adding, scrubs filler, normalizes and upserts `SUBSYSTEM-INVARIANTS` rows 1-to-1 per subsystem, and keeps `<= 3` `TIER0` + `<= 7` unscoped `TIER2` active sections in `<Project>_Lessons_Learned.md` while graduating `TIER3`–`TIER5` narratives to `Archive/<Project>_Lessons_Archive.md`), and record repeatable multi-step workflows (`Trigger -> Ordered Execution Procedure -> Verification Gate`) in `<Project>_Playbooks.md` via `--add-playbook` / `--update-playbook`:
        ```bash
        python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
          --memory-root <memory_root> --project <Project> --add-lesson \
          --symptom "<Observed failure (<=120w)>" --root-cause "<Verified root cause (<=120w)>" \
          --guardrail "<Permanent invariant enforced (<=140w)>" --files "<repo_rel_file1>[,<file2>]" \
          [--receipt "<VRF-... / SBX-...>"] [--tier TIER2] [--scope "<kind:name>"] [--force-new] \
          [--subsystem "<Module>" --must-keep "<Invariant>" --retired-bloat "<Anti-pattern>"]
        # Reinforce an existing TIER0-TIER4 lesson when catching a recurring anti-pattern variant:
        python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
          --memory-root <memory_root> --project <Project> --reinforce-lesson <LL-xxx> \
          --files "<repo_rel_file>" --retired-bloat "<Newly blocked variant>" [--must-keep "<Updated invariant>"] [--scope "<kind:name>"]
        # Record or update a portable procedural playbook (PB-xx) in <Project>_Playbooks.md:
        python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
          --memory-root <memory_root> --project <Project> --add-playbook [--playbook-id PB-xxx] [--title "<Workflow>"] \
          --trigger "<When to invoke (<=100w)>" --steps "<1. Step A -> 2. Step B (<=180w)>" \
          --verification-gate "<Exit/pass criteria (<=120w)>" --files "<repo_rel_file1>[,<file2>]" [--tier TIER2] [--scope "<kind:name>"] [--force-new]
        python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
          --memory-root <memory_root> --project <Project> --update-playbook <PB-xxx> \
          [--steps "<Updated steps>"] [--verification-gate "<Updated gate>"] [--files "<files>"] [--scope "<kind:name>"]
        python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
          --memory-root <memory_root> --project <Project> --compact-memory
        python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
          --memory-root <memory_root> --project <Project> --repair-memory
        ```
     3. **Memory Preservation, Situational Adaptation & Protected Governance Seal (`Rules 1–8`)**:
        - **Situational Adaptation & Obsolete-System Triage**: Express `TIER0`–`TIER4` guardrails as transferable principles bound to `1–4` live files (`Active Operational Binding`); treat symptom narratives as inert anti-examples. Never leave retired-system scaffolding in active tiers—repurpose in place or retire to `TIER5` (`--set-tier <ID> TIER5 --user-confirmed --reason "<Why + Active Replacement>" [--remote-turnkey "<PASS>"]`), which stamps inline `Retirement Provenance` and prunes the active Quick-Lookup row.
        - **Protected Rule & Archive Surfaces (`0444` Lock + `v1.1` Seal + `tty_turnkey` Gate)**: `memory/AGENTS.md` (`<= 180 words` / `<= 2,200 B`), `Profile/Decision_Profile.md` (`<= 60 lines`), `Standards_and_Specs/*.md` (including `Governance_and_Constraint_Architecture.md`), and `Projects/*/Archive/*_Lessons_Archive.md` (with monotonic `retired_tier5_hashes`) are locked `0444` via `--lock-memory-rules` and SHA-256 hash-sealed in `Directory/governance_seal.json` alongside every project's `SUBSYSTEM-INVARIANTS` block (`<= 320` active section lines / `<= 12` sections in `_Lessons_Learned.md`) and hash-chained `Directory/governance_audit_log.jsonl`. Modifying any protected rule/standard, removing a `TIER1` invariant, demoting `TIER0`, or retiring to `TIER5` requires halting for a **3-Part Governance Advisory** (Chesterton's Fence + Blast Radius + Diff), explicit user confirmation, and interactive `/dev/tty` or `--remote-turnkey` authorization (`--unlock-memory-rules` $\rightarrow$ edit $\rightarrow$ `--seal-governance --user-confirmed --reason "..."` $\rightarrow$ `--lock-memory-rules`).
3. **Single-Writer Task Umbrellas (`Tasks/<Entity>_Tasks.md`)**:
   - Record all `- [ ]` / `- [x]` checkboxes exclusively inside `Tasks/<Entity>_Tasks.md`, query open tasks via `--tasks [--umbrella <Entity>]`, and refresh rollup counts via `--sync-tasks`.

### Workflow D: Session Handoff & Multi-Session Kickstart (`--save-handoff` / `--kickstart`)
1. **End-of-Session Handoff Recording (`--save-handoff`)**:
   - At milestone wrap-up, overwrite `<Project>.md`'s `<!-- SESSION-HANDOFF:START/END -->` block in place (`O(1)` size; auto-refreshes `Tasks/<Entity>_Tasks.md` `AUTO-ROLLUP`; never leave already-completed `git push`/snapshot steps in `--next-steps`):
   ```bash
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --save-handoff \
     --stopped-at "<Detailed stopping state & completed milestone context>" \
     --receipt "<VRF-... / SBX-... / test receipt>" \
     --blockers "<None | [OPEN-xx] | [SANDBOX-PENDING]>" \
     --next-steps "<Step 1 | Step 2 | Step 3>" \
     --discussion "<Key decision or alignment point for next session>" \
     [--lesson-disposition "NONE:<verified non-defect cosmetic/doc reason>"]
   ```
2. **Turn-1 Cold-Resume Verification & Auto-Heal (`--kickstart`)**:
   - When resuming a project after days or weeks, verify live `git HEAD` and `tree_hash` provenance against the saved checkpoint before mutating files (`--kickstart` records `DRIFT_DETECTED` against `checkpoint_tree_hash` *first*, then automatically refreshes `Directory/*.md` and `AUTO-TREE` via write-if-changed):
   ```bash
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --kickstart
   ```
3. **Targeted Dossier & Section Reader (`--project <Project> --section <Section>`)**:
   - To fetch a specific section (`all`, `concept`, `inventory`, `specs`, `hazards`, `architecture`, `tbd`, `tasks`, `lessons`, `playbooks`, `handoff`, `hardware`, `software`) with inline task transclusion in a single CLI call:
   ```bash
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --section <Section>
   ```

### Workflow E: Add-On & Consumer Skill Memory Extension Gateway (`scripts/memory_gateway.py`)
`Ring 1` consumer skills and `Ring 2` side-loaded add-ons interact with `<memory_root>/` **exclusively** via [`scripts/memory_gateway.py`](../../scripts/memory_gateway.py) (`MEMORY_SDK_V1`; full guide in [`Addon_Memory_Integration_Playbook.md`](../../templates/community_sdk/Addon_Memory_Integration_Playbook.md))—never by importing `sync_memory.py` directly or writing raw files into `Projects/`, `Tasks/`, `Directory/`, or `Standards_and_Specs/` (`[BYPASSED_MEMORY_GATEWAY]`):
1. **Multi-Lens Proactive Context & O(1) Hydration (`context-pack` & `hydrate`)**:
   ```bash
   python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py context-pack \
     --memory-root <memory_root> --project <Project> --intent "<task_or_topic>" \
     [--domain auto] [--files "<f1,f2>"] [--lenses auto] [--depth radar|standard|deep] [--json]
   python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py hydrate \
     --memory-root <memory_root> --project <Project> --items "LL-02,Standard:<Stem>,Hub:specs,Hardware:<Part>" [--json]
   ```
2. **Validated Transactional Write Primitives (`staging-dir`, `promote-doc`, `upsert-extension-slot`, `queue-task`, `record-lesson`, `record-playbook`)**:
   - Stage unpromoted drafts in non-consumed sidecars (`memory_gateway.py staging-dir --addon <id>`), promote verified deliverables via subprocess `verify_claims.py` (`promote-doc --doc <file> --target project-extension`), write custom add-on telemetry into `Projects/<Project>/Extensions/<Project>_<Addon>.md` (`upsert-extension-slot`), and queue tasks via `queue-task`.
   - Modifying locked governance surfaces (`Standards_and_Specs/`, `AGENTS.md`, `Decision_Profile.md`, `Archive/`, or `TIER0`/`TIER5` dispositions) requires escalating via **`sudo:`** per [`ring0_sudo_protocol.md`](../skill-architect/references/ring0_sudo_protocol.md).

---

## 3. Step-Level Verification Gates

Before completing any memory initialization, project onboarding, or pre-commit wrap-up:
1. Run the deterministic memory containment and structure audit:
   ```bash
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --audit [--verify-checkpoints]
   ```
2. Confirm `0` violations across:
   - `CROSS_ENTITY_CONTAMINATION` (zero links or references between projects belonging to different `entity:` values).
   - `CHECKBOX_IN_PROJECT_HUB` (zero `- [ ]` checkboxes leaked into `Projects/<Project>/<Project>.md`).
   - `BROKEN_MEMORY_LINK` (all relative POSIX markdown links resolve on disk).
   - `MISSING_ENTITY_FRONTMATTER` (every project hub declares `entity:`, `compartment:`, and `project_type:`).
   - `MEMORY_RULE_GOVERNANCE_BREACH` / `UNLOCKED_GOVERNANCE_SURFACE` / `MEMORY_RULE_BLOAT_CEILING` / `OBSOLETE_MEMORY_ANCHOR` / `SCORING_DOC_CONFIG_DRIFT` / `STALE_CLI_FLAG_IN_ACTIVE_MEMORY` / `DUTY_CHAR_BUDGET_EXCEEDED` / `EXTERNAL_EXTENSION_MARKED_AUTHORITATIVE` (verifies `Directory/governance_seal.json`, `Directory/governance_audit_log.jsonl` hash chain, `0444` lock state, rule/duty-char ceilings, config-vs-doc scoring parity, live CLI flag parity, and `D-2A` external extension firewalls).
3. Defer full multi-project visual/index rebuilds (`--sync-visuals` and `--export-canvas`) to `pre-commit-gate` (`X -> Y -> Z`) rather than running them after intermediate mid-session edits.

---

## 4. Stop & Escalation Conditions

- **`[CROSS_ENTITY_CONTAMINATION]` Detected**: Halt immediately if any file or prompt attempts to link or copy data between two distinct customer/entity scopes (`entity: Client_A` $\leftrightarrow$ `entity: Client_B`) without explicit user authorization.
- **`[DRIFT_DETECTED]` on Session Kickstart**: If `--kickstart` reports that `checkpoint_head_sha` or `checkpoint_tree_hash` changed out-of-band since the last recorded session, surface the exact drift reasons to the user and reconcile before executing dependent code changes.
- **Quarantine Promotion Without Primary Proof**: Halt and refuse to move a specification out of `Quarantine/` if no primary CAD, code, config, or measurement anchor exists (`[TBD: ...]`).
- **`[SANDBOX-PENDING]` Gate**: Any modification to [`sync_memory.py`](scripts/sync_memory.py) or memory parser logic is a Track-2 change requiring an `OS Dry-Run (+faults)` sandbox verification pass before promotion to `[SOLVED]`.
