---
name: pre-commit-gate
description: Mandatory pre-commit and pre-push release checklist across Homunculus and managed engineering repositories. Activate this skill BEFORE running git commit or git push (or at end-of-task / end-of-session wrap-up) so project memory auto-trees, on-demand SVG diagrams, claim receipts, sandbox gates, portability checks, and compartment data-boundary audits execute once cleanly prior to commit rather than on every mid-session edit.
---

# Pre-Commit & Release Gate (`pre-commit-gate`)

This skill orchestrates the deferred end-of-task verification sequence (**`X -> Y -> Z`**) under **`1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed`**, ensuring derived artifacts and full-suite validators run once at milestone completion rather than churning on intermediate edits.

---

## 1. Pre-Flight Foundation Checks

1. **Confirm Logical Unit of Work Is Complete**:
   - Do not run the full `X -> Y -> Z` release pipeline after intermediate mid-task edits. Wait until the user's requested feature, bugfix, or documentation pass is complete.
2. **Check Track-2 Sandbox Status (`[SANDBOX-PENDING]`)**:
   - Verify whether any modified parser, validator, data-mutating script, rule, or skill is still parked at `[SANDBOX-PENDING]`. Every Track-2 item must pass `sandbox_runner.py` before final release commit.
3. **Explicit User-Readiness Gate for Remote Mutation**:
   - Never run `git push`, publish tags/releases, or mutate shared remote state without explicit user confirmation in the active turn.
4. **Optional Local Sidecar Second-Eyes**:
   - If an active local sidecar plugin is online, launch its async Second-Eyes diff review in parallel at the start of Stage X and collect findings before `git commit`.

---

## 2. Step-Level Verification Gates (`X -> Y -> Z` Sequence)

### Stage X — Synchronize Project Memory, `Lessons_Learned`, `Principles/` & Session Handoff (`project-memory` + `memory-hygiene`)
When a project memory root (`./memory` or `./vault`) is active:
1. **Mandatory 4-Archetype `Lessons_Learned` & Lineage Check**: If the session uncovered any root-cause bug (`trap`), empirical dead-end (`dead-end`), engineering trade-off (`trade-off`), or performance/architecture win (`win`), record it via `--add-lesson --archetype {trap,dead-end,trade-off,win}` (never edit historical lessons in place; use `--supersede-lesson` when refactoring/renaming modules, and propose mutual `--promote-principle` into `Principles/Engineering_Principles.md` for project-agnostic rules, or `Host_Runtime/` for local runtime constraints). When unscoped `TIER2 >= 10/12` (`>= 5/6` per-scope or `>= 26/30` total), repo anchors drift, or a milestone wraps up, activate [`memory-hygiene`](../memory-hygiene/SKILL.md) to present the **5-Column Curation Proposal Table**.
2. Refresh the changed project's structural `AUTO-TREE`, `<memory_root>/Directory/` (`Directory_Index.md` + entity-isolated `<Entity>_Directory.md` box trees), hardware/software telemetry, `SESSION-HANDOFF` stopping checkpoint, and cross-entity isolation audit *(in split memory-vault setups where `<memory_root>` lives outside `<repo>`, commit `<repo>` first so `checkpoint_head_sha` matches `HEAD` under `--verify-checkpoints`)*:

```bash
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
  --memory-root ./memory \
  --project <Project> \
  --sync-tree \
  --save-handoff \
  --stopped-at "<Milestone completed and verified>" \
  --receipt "<VRF-... / SBX-...>" \
  --next-steps "<Next session kickstart steps>" \
  [--lesson-disposition "NONE:<verified non-defect reason>"] \
  --sync-visuals \
  --audit \
  --verify-checkpoints
```

### Stage Y — Batch-Render On-Demand Diagrams & Image Cards (`visual-studio` / `doc-and-card-studio`)
If any diagram specification (`*.json`) or documentation image changed during the task, render and verify them once in batch:

```bash
# Render updated SVG diagram specs with strict collision checking
python3 <HOMUNCULUS_ROOT>/skills/visual-studio/scripts/render_diagram.py \
  --spec <spec.json> \
  --output <diagram.svg> \
  --strict

# Audit repository Markdown links, alerts, and image cards
python3 <HOMUNCULUS_ROOT>/skills/doc-and-card-studio/scripts/audit_repo_docs.py <repo_path> --skip-image-check
```

### Stage Z — Deterministic Truth, Portability, Skill Hygiene & Data-Boundary Gate
Run the four mandatory zero-defect release gates before `git commit`:

```bash
# Z1. Verify quantitative claims and anchor citations on authored technical deliverables (supports multi-target batching; exclude `*_Lessons*.md`, `Pages/`, `Host_Runtime/`, `Principles/`, and `Quarantine/` from `--sources`, and use `--require-git-clean-sources` instead of `--strict-provenance` when `--sources` includes meta-rule docs quoting example placeholder markers)
python3 <HOMUNCULUS_ROOT>/skills/claim-verification/scripts/verify_claims.py \
  --target <deliverable1.md> [<deliverable2.md> ...] \
  --sources <src1> <src2> \
  --strict-provenance

# Z2. Verify zero hardcoded paths, zero non-stdlib pip imports, and Cross-OS portability
python3 <HOMUNCULUS_ROOT>/scripts/audit_portability.py --root .

# Z3. Verify compartment & multi-customer data boundaries (staged + working tree)
python3 <HOMUNCULUS_ROOT>/scripts/audit_data_boundary.py --repo . --compartment cleanroom --worktree

# Z4. Verify skill/rule structural hygiene and zero Rule-to-Rule 3-gram bloat
python3 <HOMUNCULUS_ROOT>/skills/skill-architect/scripts/audit_skill_hygiene.py --root . --audit --strict-structure

# Z5. When ./memory is active, run the < 100 ms memory hygiene anti-poisoning gate (dead repo anchors, stale flags, spec drift, entity bleed)
python3 <HOMUNCULUS_ROOT>/skills/memory-hygiene/scripts/audit_memory_hygiene.py --memory-root ./memory --project <Project> --check-commit
```

---

## 3. Stop & Escalation Conditions

- **Any Non-Zero Validator Exit (`[GATE BLOCKED]`)**: If Stage X, Y, or Z returns a non-zero exit code, halt the commit immediately, fix the underlying root cause, and re-run the failed gate.
- **Context Window Compaction Recommendation (`/compact`)**: After completing a major milestone `git commit` or `git push`, recommend `/compact` to the user to keep the active context window token-lean.
