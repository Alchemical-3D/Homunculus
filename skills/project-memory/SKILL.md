---
name: project-memory
description: Dual-Mode Engineering Memory (`Headless` Markdown + `Obsidian` Vault) manager and templatizing skill. Activate on Turn 1 whenever the user queries, onboards, audits, or updates any project, task umbrella, lesson learned, quarantine note, or deliverable template across `<memory_root>/`.
---

# Skill: Dual-Mode Project Memory & Templatization (`project-memory`)

Layout & zero-script fallback: [`Memory_Setup_README.md`](../../docs/Memory_Setup_README.md).

---

## 1. Pre-Flight Foundation Checks

1. **Memory Root Resolution**: Locate `<memory_root>` via `.homunculus.json` (`memory_dir`), `--memory-root`, `HOMUNCULUS_MEMORY_ROOT`, or `./memory` / `./vault`; initialize if missing via [`sync_memory.py`](scripts/sync_memory.py) (`--init-memory`) or [`templates/memory/`](../../templates/memory/).
2. **Read-Only Triage vs. Active Project Kickstart**:
   - **Read-Only Triage (`0` `run_command` Prompts)**: 1 parallel `read_file` batch across `.homunculus.json`, `<memory_root>/Directory/Directory_Index.md`, and `<memory_root>/Tasks/<Entity>_Tasks.md` (`AUTO-ROLLUP`).
   - **Active Work / Audit**: Read `<memory_root>/AGENTS.md`, `Directory/Directory_Index.md` (or `Directory/<Entity>_Directory.md` once `entity:` is known), and `Projects/<Project>/<Project>.md` (plus `_Lessons_Learned.md` / `Profile/Decision_Profile.md` when editing/auditing), then run `sync_memory.py --memory-root <memory_root> --project <Project> --kickstart` (`--rebind-station [--dry-run]` on `[STATION_REANCHORED]`; `0` `ls`/`find` scans throughout, including post-write checks).
3. **Entity Isolation (`CROSS_ENTITY_CONTAMINATION`)**: Check `<Project>.md` `entity:` frontmatter and forbid cross-entity citations across `Projects/`, `Tasks/`, and `Directory/`.

---

## 2. Core Workflows & Separate Telemetry Functions

### Workflow A: Initialize or Onboard (`--init-memory` / `--init-project`)
```bash
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
  --memory-root <memory_root> --init-project <Project> --repo-path <repo_path> \
  --type <hardware|software|hybrid> --entity "<Client_or_Org>" --compartment <private|public|cleanroom>
```
`<memory_root>/Templates/` stays sparse by default (only `--eject-templates` local overrides / `Color_Palettes/*.md`); `Projects/<Project>/Templates/` is created on demand via `--project <Project> --create-project-template <Name>`.

### Workflow B: Domain Telemetry & Tree Sync (`--sync-hardware` vs. `--sync-software`)
```bash
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --project <Project> --sync-hardware   # -> <Project>_Hardware.md (CAD/PCB/cfg)
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --project <Project> --sync-software   # -> <Project>_Software.md (CLI/schema/tests)
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --project <Project> --sync-tree       # Single project AUTO-TREE
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --sync-trees [--sync-directory]       # Batch at pre-commit-gate
```

### Workflow C: Quarantine, Lessons Learned & Protected Governance
1. **Per-Project Quarantine (`Projects/<Project>/Quarantine/`, `QUARANTINE_NOTE_V1`)**: Top-level `<memory_root>/Quarantine/` is forbidden (`TOP_LEVEL_QUARANTINE_FORBIDDEN`). Store unverified scratch notes, preliminary quotes, and open `[TBD: ...]` items inside `<Project>.md`'s `<!-- QUARANTINE-ZONE:START -->` or `Projects/<Project>/Quarantine/` (via `memory_gateway.py quarantine-note` / `Quarantine_Note.md`: `project`, `entity`, `compartment`, `quarantine: true`, `authoritative: false`, `[QUARANTINED — DO NOT CITE AS FACT]`). Query rollups via `--tbd-ledger [--umbrella <Entity>]`. Never cite quarantined content; promote only after `verify_claims.py` passes against primary sources.
2. **Pre-Edit Recall, 4-Archetype Lessons (`LL-xx`/`ADR-xx`), `Principles/` (`PRIN-xx`), `Host_Runtime/` (`LL-HOST-xx`/`LL-WS-xx`) & Playbooks (`PB-xx`)**:
   Paginated books keep `<Project>_Lessons_Learned.md` & `Pages/*_Lessons_Vol_NN.md` (`SUBSYSTEM-INVARIANTS` + `<= 3` `TIER0` + `<= 12` unscoped / `<= 6` per-scope / `<= 30` total `TIER2`, graduating `TIER3`–`TIER5` to `Archive/*_Lessons_Archive*.md` `<= 22,528 B` roll / `24,576 B` hard page), `<memory_root>/Principles/` (`PRIN-xx`, `<= 15` unscoped / `<= 24` total, `entity: "shared"`, `compartment: "cleanroom"`, `authoritative: false`, `0.78x`/`1.00x` recall), `Host_Runtime/` (`entity: "shared"`, `compartment: "private"`, `authoritative: false`, `0.82x`/`0.95x` recall), and `<Project>_Playbooks.md` (`authoritative: false`) crisp; `--preflight <script.py>` checks `scripts/script_contracts.json` (`.cache/preflight_state.json`), `--recall` enforces `[SCOPE_SUPPRESSED: N]` + Proposal B age taper + Proposal D archetype MMR, and `--lesson-id LL-xxx|PRIN-xxx` / `--playbook-id PB-xxx` avoid dumping `> 30` lines of `0444` `Archive/`:
   ```bash
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --preflight <script.py> [--scope <kind:name>] [--invariants]
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --recall "<query>" [--scope <kind:name>] [--top-k 3]
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> [--project <Project>] --lesson-id LL-xxx   # or PRIN-xxx / --playbook-id PB-xxx
   ```
   `-` `--add-lesson` supports `--archetype {trap,dead-end,trade-off,win}`, checks `Cosine >= 0.72` deduplication, scrubs filler, and upserts `SUBSYSTEM-INVARIANTS`; never edit historical lessons in place—use [`memory-hygiene`](../memory-hygiene/SKILL.md) (`--supersede-lesson` for `0444` `TIER5` archival + `Historical Context (Inert Origin)`, or mutual `--promote-principle` with `[PRINCIPLE_ENTITY_BLEED_BLOCKED]` + `0600` `LIN-<12hex>` lineage):
   ```bash
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --add-lesson [--archetype trap|dead-end|trade-off|win] \
     --symptom "<Field 1 (<=120w)>" --root-cause "<Field 2 (<=120w)>" --guardrail "<Field 3 (<=140w)>" \
     --files "<file1>[,<file2>]" [--receipt "<VRF-... / SBX-...>"] [--tier TIER2] [--scope "<kind:name>"] [--force-new] \
     [--subsystem "<Module>" --must-keep "<Invariant>" --retired-bloat "<Anti-pattern>"]
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --supersede-lesson <OLD_ID> [--archetype trap|dead-end|trade-off|win] \
     --historical-context "<1-sentence inert origin>" --symptom "<F1>" --root-cause "<F2>" --guardrail "<Live F3>" \
     [--files "<live_file_or_Hub.md>"] [--scope "pattern:<topic>"] --user-confirmed --reason "<Rationale>"
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> [--project <SourceProject>] --promote-principle [<SOURCE_ID>] \
     --title "<Generic Principle>" --archetype <trap|dead-end|trade-off|win> --symptom "<F1>" --root-cause "<F2>" --guardrail "<F3>" \
     [--keep-source-active | --retire-source] --user-confirmed --reason "<Transferability rationale>"
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --reinforce-lesson <LL-xxx> \
     --files "<file>" --retired-bloat "<Variant>" [--must-keep "<Updated invariant>"] [--scope "<kind:name>"]
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --add-playbook [--playbook-id PB-xxx] [--title "<Workflow>"] \
     --trigger "<Trigger (<=100w)>" --steps "<1. A -> 2. B (<=180w)>" --verification-gate "<Exit (<=120w)>" \
     --files "<file1>[,<file2>]" [--tier TIER2] [--scope "<kind:name>"] [--force-new]
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --update-playbook <PB-xxx> \
     [--steps "<Updated>"] [--verification-gate "<Updated>"] [--files "<files>"] [--scope "<kind:name>"]
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --add-host-runtime-lesson --symptom "<F1>" --root-cause "<F2>" --guardrail "<F3>" [--scope "<kind:name>"]
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --compact-memory   # or --repair-memory / --init-principles / --init-host-runtime / --migrate-option-d-plus [--dry-run] / --trace-lineage <ID>
   ```
3. **Retirements (`TIER5`) & `0444` Governance Lock**:
   Bind active guardrails (`TIER0`–`TIER4`) to `1–4` live files; retire obsolete items via `--set-tier <ID> TIER5 --user-confirmed --reason "<Why + Active Replacement>" [--remote-turnkey "<PASS>"]`. `memory/AGENTS.md` (`<= 180 words` / `<= 2,200 B`), `Profile/Decision_Profile.md` (`<= 60 lines`), `Standards_and_Specs/*.md` (`Governance_and_Constraint_Architecture.md`), `Archive/*_Lessons_Archive*.md` (`retired_tier5_hashes`), and `SUBSYSTEM-INVARIANTS` (`<= 420` page lines / `<= 22,528 B` roll) stay sealed `0444` (`--lock-memory-rules`, `Directory/governance_seal.json`, `Directory/governance_audit_log.jsonl`). Edits to locked rules, `TIER1` deletions, `TIER0` demotions, or `TIER5` retirements require a **3-Part Governance Advisory** + `/dev/tty` or `--remote-turnkey`: `--unlock-memory-rules` $\rightarrow$ edit $\rightarrow$ `--seal-governance --user-confirmed --reason "..."` $\rightarrow$ `--lock-memory-rules`.
4. **Tasks (`Tasks/<Entity>_Tasks.md`)**: Keep `- [ ]` / `- [x]` checkboxes solely in `Tasks/<Entity>_Tasks.md` (`--tasks [--umbrella <Entity>]`, `--sync-tasks`).

### Workflow D: Handoff, Kickstart & Section Reader
```bash
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
  --memory-root <memory_root> --project <Project> --save-handoff \
  --stopped-at "<State & milestone>" --receipt "<VRF-... / SBX-...>" \
  --blockers "<None | [OPEN-xx] | [SANDBOX-PENDING]>" --next-steps "<Step 1 | Step 2>" \
  --discussion "<Decision point>" [--lesson-disposition "NONE:<reason>"]
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --project <Project> --kickstart
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --project <Project> --section <all|concept|inventory|specs|hazards|architecture|tbd|tasks|lessons|playbooks|handoff|hardware|software>
```
`--save-handoff` overwrites `<!-- SESSION-HANDOFF:START/END -->` in place (never leave completed push/snapshot steps in `--next-steps`); `--kickstart` checks `checkpoint_head_sha` / `checkpoint_tree_hash` (`DRIFT_DETECTED` first) and refreshes `Directory/*.md` + `AUTO-TREE` via write-if-changed.

### Workflow E: Memory Extension Gateway (`scripts/memory_gateway.py`)
`Ring 1/2` modules use [`scripts/memory_gateway.py`](../../scripts/memory_gateway.py) (`MEMORY_SDK_V1`, [`Addon_Memory_Integration_Playbook.md`](../../templates/community_sdk/Addon_Memory_Integration_Playbook.md)) exclusively (`[BYPASSED_MEMORY_GATEWAY]` blocks direct `import sync_memory` or raw `<memory_root>` writes):
```bash
python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py context-pack --memory-root <memory_root> --project <Project> --intent "<topic>" [--domain auto] [--files "<f1,f2>"] [--lenses auto] [--depth radar|standard|deep] [--json]
python3 <HOMUNCULUS_ROOT>/scripts/memory_gateway.py hydrate --memory-root <memory_root> [--project <Project>] --items "LL-02,PRIN-01,Standard:<Stem>,Hub:specs,Hardware:<Part>" [--json]
```
Mutation primitives: `staging-dir --addon <id>`, `promote-doc --doc <file> --target project-extension`, `upsert-extension-slot`, `quarantine-note` (`PROJECT_REQUIRED_FOR_QUARANTINE`), `queue-task`, `record-lesson [--archetype ...]`, `suggest-principle [--user-confirmed --reason "..."]`, `record-playbook`. Locked governance edits require **`sudo:`** ([`ring0_sudo_protocol.md`](../skill-architect/references/ring0_sudo_protocol.md)).

---

## 3. Step-Level Verification Gates

Run at onboarding or `pre-commit-gate` wrap-up (`--sync-visuals` / `--export-canvas` deferred to `X -> Y -> Z`):
```bash
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --audit [--verify-checkpoints]
```
Confirm `0` violations across: `CROSS_ENTITY_CONTAMINATION`, `CHECKBOX_IN_PROJECT_HUB`, `BROKEN_MEMORY_LINK` (POSIX relative paths), `MISSING_ENTITY_FRONTMATTER`, `TOP_LEVEL_QUARANTINE_FORBIDDEN`, `MISSING_QUARANTINE_FRONTMATTER`, `QUARANTINE_MARKED_AUTHORITATIVE`, `MEMORY_RULE_GOVERNANCE_BREACH`, `UNLOCKED_GOVERNANCE_SURFACE`, `MEMORY_RULE_BLOAT_CEILING`, `OBSOLETE_MEMORY_ANCHOR`, `SCORING_DOC_CONFIG_DRIFT`, `STALE_CLI_FLAG_IN_ACTIVE_MEMORY`, `DUTY_CHAR_BUDGET_EXCEEDED`, `EXTERNAL_EXTENSION_MARKED_AUTHORITATIVE`.

---

## 4. Stop & Escalation Conditions

- **`[CROSS_ENTITY_CONTAMINATION]`**: Halt on cross-entity links (`Client_A` $\leftrightarrow$ `Client_B`) without explicit turn authorization.
- **`[DRIFT_DETECTED]`**: Reconcile out-of-band `checkpoint_head_sha` / `checkpoint_tree_hash` drift before dependent code edits.
- **Unverified Quarantine Promotion**: Refuse promotion from `Projects/<Project>/Quarantine/` lacking primary proof (`[TBD: ...]`).
- **`[SANDBOX-PENDING]`**: Parser or [`sync_memory.py`](scripts/sync_memory.py) changes require `OS Dry-Run (+faults)` verification before `[SOLVED]`.
