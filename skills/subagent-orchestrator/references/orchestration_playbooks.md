# Subagent Swarm Orchestration Playbooks

## Playbook 1 — Multi-Shard Read-Only Repository Audit (`research` Workers)

Use when auditing $\ge 3$ files or multiple subsystems across a repository while keeping the Primary Thread context window lean.

1. **Pre-Flight**: Read `<memory_root>/Projects/<Project>/<Project>.md` (`AUTO-TREE`) to partition files into `2–4` non-overlapping shards.
2. **Dispatch Banner**:
   `[DISPATCH] Launching 2 subagents (research, Model='flash') across shards: [Shard A: core/rules, Shard B: skills/scripts]`
3. **Worker Prompt Template**:
   ```text
   Task: Audit assigned shard files for <specific engineering objective>.
   Assigned Shard: <list of exact file paths>
   Constraints:
   - Read-only mode. Do not mutate files.
   - Tag every finding with [VERIFIED FACT], [CLI TELEMETRY], [TBD: <var>], or [CONFLICT].
   - Provide exact path#Lstart-Lend and a verbatim 1-3 line quote for every finding.
   - Halt immediately with [EXTRACTION BLOCKED — ABORTED] if any file read fails.
   ```
4. **Reconciliation**: Primary Thread verifies cross-shard interfaces, reads `30–80` line windows around any target requiring edits, and applies `[MEMORY_DELTA]` updates to `<memory_root>/`.

---

## Playbook 2 — Hardware CAD & Firmware Telemetry Sweep (`self` CLI Worker)

Use when extracting 3D CAD geometry (`.step`, `.stl`) and firmware config (`.cfg`, `.ini`) across a hardware project.

1. **Dispatch Banner**:
   `[DISPATCH] Launching 1 subagent (self, Model='flash') for pipe-free CLI telemetry on <repo_path>`
2. **Worker Execution**:
   - Run `python3 <HOMUNCULUS_ROOT>/skills/subagent-orchestrator/scripts/inspect_hardware_ecosystem.py --repo <repo_path> --json-out <scratch_json>`.
   - Return `inventory_sha256`, bounding boxes, cylinder bore summaries, and pin assignments without reading raw `.step`/`.stl` spline text into context.
3. **Primary Thread Update**:
   - Run `sync_memory.py --memory-root ./memory --project <Project> --sync-hardware` to persist verified telemetry into `<Project>_Hardware.md`.
