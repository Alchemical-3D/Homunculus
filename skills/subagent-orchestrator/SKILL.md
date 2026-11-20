---
name: subagent-orchestrator
description: Use this skill whenever delegating parallel or context-heavy workloads to subagents, running multi-file or cross-repository scatter-gather audits, switching or steering subagent model tiers ([lite], [fast], [deep], [neon]/[carbon]/[frontier], Gemini 4 Hydrogen Low/Med/High/XHigh, Neon, Carbon, or Claude haiku/sonnet/opus), checking git HEAD provenance diffs, inspecting hardware CAD (.step/.stl) or Klipper/firmware (.cfg) telemetry, or synchronizing multi-repo code and documentation with minimal token overhead and verifiable accuracy.
---

# Subagent Swarm Orchestrator & Hardware Telemetry (`subagent-orchestrator`)

This skill governs parallel subagent dispatch, harness-agnostic model tiering, Anchored Evidence Packets, and deterministic 3D CAD / firmware envelope delegation (`hardware-cad-inspector`) under **`1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed`**.

---

## 1. Pre-Flight Foundation Checks

1. **Turn-1 Memory, `Directory/` & Shard-Scoped Telemetry Check**:
   - Before spawning subagents across a project, the Primary Thread runs Turn-1 kickstart (`sync_memory.py --project <Project> --kickstart`) alongside a single parallel `read_file` batch (`<memory_root>/Projects/<Project>/<Project>.md` `AUTO-TREE`, `<memory_root>/Directory/<Entity>_Directory.md`, and `<Project>_Hardware.md` / `<Project>_Software.md`), embedding relevant invariants and file paths into each worker prompt; spawned subagents read **only** their assigned shard files (plus `<Project>_Hardware.md` / `<Project>_Software.md` when verifying telemetry) in 1 parallel `read_file` batch—never re-reading full vault directories or `<Project>_Lessons_Learned.md` across every worker.
   - If uncommitted files were added, renamed, or deleted in the current session since the last `.py` CLI run, execute `python3 <HOMUNCULUS_ROOT>/scripts/homunculus_paths.py --ensure-fresh --quiet` before dispatching read-only `research` scouts. If the project is unindexed or `CACHE_STALE`, run `sync_memory.py` (and optional `inspect_hardware_ecosystem.py --repo <repo_path>` when `hardware-cad-inspector` is present) so workers receive verified structural maps instead of running blind `find`/`ls`/`os.listdir` sweeps.
2. **Partition Disjoint Shards (`2–4` Workers Max)**:
   - Assign each subagent `1–2` repositories or disjoint subsystem directories so workers never collide on files or duplicate reads.
   - Enforce **Single-Writer Memory**: subagents never mutate `<memory_root>/` directly; they return a structured `[MEMORY_DELTA]` block for the Primary Thread to reconcile.
3. **Explicit Harness-Agnostic Model Tier Selection & Antigravity Dispatch**:
   - Keep unguarded `Model: 'inherit'` **banned** under Frontier coordinators (`Neon`, `Carbon`, `Opus`, `Argon`). Never auto-select or fall back to Orchestrator models (`gemini-pro-orchestrator*` conflict with portability and split two-phase prompt cache: `83.6%` vs `94.7–95.0%` on standard `Carbon`/`Hydrogen`). Select the explicit tier required by task complexity (`Routing = max(Complexity_Floor, User_Inline_Tag)`):

| Complexity Tier | Inline Tag | Antigravity / Gemini Target | Claude Code / Cowork | Dispatch Rule & Permitted Scope |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1 (Scout)** | `[lite]` | `gemini-4-hydrogen-low` | `'haiku'` | Single-fact file/line probes (`<= 2` files) via `swarm` or `agy -p`. |
| **Tier 2 (Standard)** | `[fast]` *(default)* | `gemini-4-hydrogen-medium` -> `-high` | `'sonnet'` | Multi-file extraction & CLI checks (`Medium`), edit/verify (`High`). *(Never pass `'flash'` — routes to sunsetting `gemini-3.8-flash-tiered`.)* |
| **Tier 3 (Full Base)** | `[deep]` | `gemini-4-hydrogen-xhigh` | `'opus'` | Default `*-Full` base, cross-repo synthesis & adversarial `+faults` audits. |
| **Tier 4 (Escalation)** | `[neon]` / `[carbon]` / `[frontier]` | `gemini-4-neon-high` / `gemini-4-carbon-high` | `'opus'` | Explicit user-requested deepest reasoning ceiling (`"go deeper"`). |

   - **Antigravity Tool Routing (`swarm` vs `invoke_subagent` / `define_subagent`)**:
     - `swarm(action="add", model="gemini-4-hydrogen-...", workspace="branch")`: pins explicit Hydrogen/Neon/Carbon models across tiers (never share one `swarm` board across `Blind` + `Visible` arms), **but does NOT mount lazy MCP tools (`call_mcp_tool` absent) and does NOT trigger `PreInvocation` hooks (`hook_injected=false`)**.
     - `invoke_subagent(TypeName="self", Model="inherit")` / `define_subagent(EnableMCPTools=True)` / `agy -p --model ...`: preserve both lazy MCP (`call_mcp_tool`) and `PreInvocation` hooks. Since `invoke_subagent(Model='flash')` routes to sunsetting `gemini-3.8-flash-tiered` and unguarded `Model='inherit'` is banned under Frontier coordinators, use `invoke_subagent(Model='inherit')` only when the parent matches the target Hydrogen tier, or `agy -p --model <tier>` when cross-tier pinning + MCP/hooks are required.
4. **Optional Local Sidecar First**:
   - If an active local sidecar plugin is online, route stateless single-pass file mapping, isolated drafting, or diff review (within its live Tier capability) to the sidecar before spawning cloud subagents; reserve cloud subagents for multi-step tool loops, web/external access, cross-repo/branched edits, `handoff_to_cloud`, or explicit cloud-tier tags.

---

## 2. Step-Level Verification Gates

### Gate 1 — Deterministic CAD & Firmware Envelope Telemetry (`hardware-cad-inspector`) & Zero-Reconnaissance Discipline
Never read raw `.step`, `.stp`, `.stl`, or `.3mf` files in LLM context or run ad-hoc `python3`/`grep`/`sed` loops to guess dimensions, bounding boxes, hole functions, or fastener counts (`ZERO_ADHOC_CAD_PARSING`), and never waste turns on `find`/`--help`/`python3 -c` reconnaissance:
- **Direct Script & CLI Resolution (`0` `find` or `--help` Calls)**: Resolve oracle script paths directly from `<skills>` or `<HOMUNCULUS_ROOT>/addons/` (`<skill_or_addon_dir>/scripts/<script>.py`) and read [`references/oracle_cli_cheatsheet.md`](references/oracle_cli_cheatsheet.md) on Turn 1 instead of running `find / -name "*.py"` or `--help`.
- **Single-Call STEP/STL Outer Envelope Telemetry (`0` Ad-Hoc `python3` CAD Loops)**: When the optional `hardware-cad-inspector` add-on is present, `inspect_hardware_ecosystem.py --repo /path/to/repo [--memory-root ./memory --project <Project>]` deterministically extracts STL outer envelopes (`X × Y × Z mm`), volumes (`cm³`), STEP-sync drift, closed `360°` circular surface diameters (`Ø mm`), and firmware `.cfg` pinouts in a single execution (`[CAD STOP GATE — ONE-PASS TELEMETRY COMPLETE]`). Design intent (fastener counts, hole functions, and part-to-part mating) belongs strictly to the engineer—bind functional hardware claims strictly to `BOM.md` and `Assembly_Guide.md`, or tag `[TBD: Confirm design intent with engineer]`.
- **Batch All Source Reads in Parallel**: Read `README.md`, `BOM.md`, `Assembly_Guide.md`, `Print_Settings.md`, and firmware `.cfg` files in a single parallel `read_file` turn.

### Gate 2 — Emit 1-Line `[DISPATCH]` Banner & Require Anchored Evidence Packets
Before invoking subagents, output a 1-line dispatch summary:
`[DISPATCH] Launching <N> subagents (<TypeName>, Model=<tier>) across shards: <shard_list>`

Every subagent prompt must require an **Anchored Evidence Packet** response containing:
1. **Claim Tag**: `[VERIFIED FACT]`, `[CAD TELEMETRY]`, `[CLI TELEMETRY]`, `[SPATIAL / DFM ADVISORY]`, `[TBD: <var>]`, or `[CONFLICT]`.
2. **Exact Citation**: `path/to/file#Lstart-Lend` plus a verbatim `1–3` line slice.
3. **Provenance Receipt**: `git HEAD SHA`, `inventory_sha256`, or `VRF-<12hex>` (whenever a subagent writes a `.md` technical report or spec, it must run `verify_claims.py --target <deliverable.md> --sources <repo_dir> [<telemetry_md_or_json>]` *after* `write_file` and achieve `Unbacked Claims: 0` before returning).
4. **`[MEMORY_DELTA]`**: Proposed updates for `<memory_root>/Projects/<Project>/` (applied only by the Primary Thread after cross-shard verification).

### Gate 3 — Pre-Mutation Window Read by Primary Thread
Before the Primary Thread calls `edit_file` on any target cited by a subagent's `1–3` line hunk, read the surrounding `30–80` line window directly to verify control flow, table headers, and indentation.

---

## 3. Stop & Escalation Conditions

- **Subagent Extraction Block (`[EXTRACTION BLOCKED — ABORTED]`)**: If any subagent encounters a missing file, permission denial, or failed CLI oracle, it must halt immediately and return `[EXTRACTION BLOCKED — ABORTED]` rather than guessing from filenames.
- **Cross-Shard Interface Conflict (`Tier-A Pre-Cascade Halt`)**: If Shard Worker A and Shard Worker B return conflicting interface specs (e.g., mismatched fastener bore vs. BOM row, or mismatched API schema), halt immediately before writing dependent code and surface the conflict to the user.
- **Cross-Entity Firewall**: Never dispatch a single subagent across repositories belonging to two different restricted customer/partner entities (`entity:` frontmatter mismatch).
