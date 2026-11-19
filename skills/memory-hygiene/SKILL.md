---
name: memory-hygiene
description: Ring-0 engineering memory hygiene, lineage maturation, 4-archetype lesson capture (trap, dead-end, trade-off, win), and cross-cutting principle promotion skill. Activate during pre-commit-gate (--check-commit), milestone wrap-ups, TIER2 window overcrowding (>= 10/12 unscoped or >= 5/6 per-scope), repo file renames/deletions, or whenever curating project lessons, Host_Runtime/ rules, and promoting decontaminated principles into Principles/Engineering_Principles.md.
---

# Skill: Engineering Memory Hygiene, Lineage & Principles (`memory-hygiene`)

Preserves **Immutable Historical Truth** while keeping active `TIER0`–`TIER2` memory razor-sharp and `0%` poisoned across refactors (`1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed`). Works in lockstep with [`project-memory`](../project-memory/SKILL.md), [`claim-verification`](../claim-verification/SKILL.md), [`engineering-sandbox`](../engineering-sandbox/SKILL.md), and [`pre-commit-gate`](../pre-commit-gate/SKILL.md).

---

## 1. Pre-Flight Foundation Checks

1. **Resolve `<memory_root>`, Kickstart & Scope**: Locate `<memory_root>` via `.homunculus.json` (`memory_dir`), `--memory-root`, or `./memory`; read `Directory/Directory_Index.md` and `Projects/<Project>/<Project>.md`, verify `entity:` and `compartment:` boundaries, and run `sync_memory.py --memory-root <memory_root> --project <Project> --kickstart` to refresh `AUTO-TREE`/`Directory/` and surface live repo + `Version_Logs/` paths (`0` `ls`/`find` scans).
2. **Never Edit Historical Lessons In Place**: Original lessons carry audit provenance. Never rewrite an older lesson body to hide retired flags or renamed files; use atomic `--supersede-lesson` (`0444` `TIER5` archival + `Derived from` lineage) or `--reinforce-lesson`.
3. **Mutual Governance Lock**: Either the Engineer or AI Co-Engineer may suggest supersession, retirement, or principle promotion (`[PROMOTION_SUGGESTED]`), and every execution requires explicit mutual sign-off (`--user-confirmed --reason "..."`).

---

## 2. Step-by-Step Execution Procedures

### Step A: Fast Pre-Commit Poisoning Gate & Deep Hygiene Audit (`audit_memory_hygiene.py`)
Run [`audit_memory_hygiene.py`](scripts/audit_memory_hygiene.py) in `< 100 ms` `--check-commit` mode during [`pre-commit-gate`](../pre-commit-gate/SKILL.md), or `--audit --suggest-promotions` at milestone curation:

```bash
# Fast < 100 ms pre-commit check (blocks dead repo anchors, stale CLI flags, numeric spec drift, & entity bleed)
python3 <HOMUNCULUS_ROOT>/skills/memory-hygiene/scripts/audit_memory_hygiene.py \
  --memory-root ./memory --project <Project> --check-commit

# Full curation audit + cross-cutting principle promotion scan
python3 <HOMUNCULUS_ROOT>/skills/memory-hygiene/scripts/audit_memory_hygiene.py \
  --memory-root ./memory [--project <Project>] --audit --suggest-promotions
```

When unscoped `TIER2 >= 10/12`, any scope hits `>= 5/6`, total active `TIER2 >= 26/30`, repo anchors drift, or a milestone wraps up, present the **5-Column Curation Proposal Table** (`| ID & Current Tier | Archetype | Hygiene Signal / Trigger | Proposed Action | Target Destination & Governance Gate |`) to the user before mutating memory (promote cross-project local-model/host rules to `Host_Runtime/` instead of cleanroom `Principles/`).

### Step B: Capture All Four Engineering Archetypes (`--archetype`)
Log discoveries beyond bugfixes via [`sync_memory.py`](../project-memory/scripts/sync_memory.py) (or [`memory_gateway.py`](../../scripts/memory_gateway.py) `record-lesson --archetype`):
- **`trap`** *(Default)*: `Symptom / Trap` $\rightarrow$ `Root Cause` $\rightarrow$ `Verified Resolution & Permanent Guardrail`
- **`dead-end`**: `Hypothesis / Path Tried` $\rightarrow$ `Why It Failed (Empirical Receipt)` $\rightarrow$ `Transferable Lesson & Revisit Condition`
- **`trade-off`**: `Decision Context & Options` $\rightarrow$ `Why Chosen Path Won (& Cost Paid)` $\rightarrow$ `Transferable Rule & Invalidation Boundary`
- **`win`**: `Bottleneck / Challenge` $\rightarrow$ `Mechanism & Measured Gain` $\rightarrow$ `Reusable Pattern & Integration Blueprint`
- **Worklog Back-Links (`UNHARVESTED_WORKLOG_ARCHETYPE`)**: When capturing an entry from `Projects/<Project>/Version_Logs/*.md`, append a 1-line `Recorded as LL-xx` note in that worklog file so future hygiene scans treat it as harvested.

### Step C: Same-Entity Lineage Maturation (`--supersede-lesson`)
When a module is refactored, renamed, or retired within the same project:
1. Anchor to the new live file(s), or to `<Project>.md` + `--scope pattern:<topic>` when the underlying code was retired yet the engineering lesson remains valuable for the project.
2. Run atomic supersession so the **unedited original** moves to `0444` `TIER5` `Archive/` (`Superseded-By: <NEW_ID>`) and `<NEW_ID>` records `- **Historical Context (Inert Origin):** <1 sentence>` (exempted from live CLI/spec checks):

```bash
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
  --memory-root ./memory --project <Project> --supersede-lesson <OLD_ID> \
  --archetype <trap|dead-end|trade-off|win> \
  --historical-context "<1-sentence inert historical origin>" \
  --symptom "<Current Field 1>" --root-cause "<Current Field 2>" --guardrail "<Live Field 3>" \
  [--files "<live_file_or_Hub.md>"] [--scope "pattern:<topic>"] \
  --user-confirmed --reason "<Approved maturation rationale>"
```

### Step D: Mutual Cross-Cutting Principle Promotion (`Principles/Engineering_Principles.md`)
When a lesson generalizes across projects (`0.78x` cross-cutting recall / `1.00x` domain match):
1. Strip **100%** of entity names, project names, `LL-xx`/`PB-xx` IDs, and local OS paths (`[PRINCIPLE_ENTITY_BLEED_BLOCKED]` fails closed on any leak).
2. Stage a proposal via `memory_gateway.py suggest-principle` (or present in chat), ask whether to `--keep-source-active` or `--retire-source`, and execute on approval:

```bash
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
  --memory-root ./memory [--project <SourceProject>] --promote-principle [<SOURCE_ID>] \
  --title "<Generic Engineering Principle>" --archetype <trap|dead-end|trade-off|win> \
  --symptom "<Generic Field 1>" --root-cause "<Generic Field 2>" --guardrail "<Generic Field 3>" \
  [--scope "domain:<domain>"] [--keep-source-active | --retire-source] \
  --user-confirmed --reason "<Approved transferability rationale>"

# Authorized deep lineage trace (enforces LINEAGE_ENTITY_CLEARANCE_REQUIRED across foreign entities):
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
  --memory-root ./memory [--project <CallerProject>] --trace-lineage <PRIN-xx|LIN-12hex>
```

---

## 3. Step-Level Verification Gates

1. Run `audit_memory_hygiene.py --memory-root <memory_root> --project <Project> --check-commit` (`exit 0`).
2. When `--kickstart` flagged `DRIFT_DETECTED`, also sync `_Hardware.md` / `_Software.md` (`--sync-hardware` / `--sync-software`), update `Tasks/<Entity>_Tasks.md` if affected, and run `--save-handoff` + `sync_memory.py --memory-root <memory_root> --audit --verify-checkpoints` (`exit 0`, checking `0600` `Directory/lineage_registry.json`, `0444` `Principles/Archive/`, and `0` `PRINCIPLE_ENTITY_BLEED_BLOCKED`).
3. When authoring standalone or repo documentation alongside curation, anchor citations strictly to primary repository files (never internal `Version_Logs/`, `Archive/`, `Pages/`, `Host_Runtime/`, or `Principles/` paths), assign a separate `[TBD: <property>]` tag to each individual unrecorded parameter (avoiding combined multi-parameter tags) once in the main spec table without echoing bracketed `[TBD]` tokens in headings or summary prose, and run [`verify_claims.py`](../claim-verification/scripts/verify_claims.py) (`--target <doc.md> --sources <repo_dir>`) + `audit_repo_docs.py` (`0` post-write `ls`/`find` probes).
4. Any edits to [`audit_memory_hygiene.py`](scripts/audit_memory_hygiene.py) or [`sync_memory.py`](../project-memory/scripts/sync_memory.py) remain `[SANDBOX-PENDING]` until [`sandbox_runner.py`](../engineering-sandbox/scripts/sandbox_runner.py) `OS Dry-Run (+faults)` passes.

---

## 4. Stop & Escalation Conditions

- **`[PRINCIPLE_ENTITY_BLEED_BLOCKED]`**: Halt promotion immediately if any client/entity token, project stem, ticket ID, or user path appears in candidate `Principles/` prose; rewrite in pure domain terms first.
- **`[DEAD_REPO_FILE_ANCHOR]` / `[ACTIVE_NUMERIC_SPEC_DIVERGENCE]`**: Block `git commit` at `pre-commit-gate` until the stale lesson is superseded, reinforced, or retired with `--user-confirmed`.
- **`[LINEAGE_ENTITY_CLEARANCE_REQUIRED]`**: Never bypass cross-entity lineage redaction without explicit current-turn operator approval (`--user-confirmed`).
