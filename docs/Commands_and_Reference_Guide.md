<div align="center">

# 🧭 Homunculus Commands, Tools & Interaction Reference

**Every Chat Trigger, Slash Command, MCP Action, CLI Subcommand, Installer Flag, and Lifecycle Hook — Plus Exactly What Each Touches**

[**🏠 Main Landing Page**](../README.md) &nbsp;•&nbsp; [**🚀 Quick-Start Guide**](Quick_Start_and_Setup_Guide.md) &nbsp;•&nbsp; [**🧠 Memory & Obsidian**](Memory_and_Obsidian_Guide.md) &nbsp;•&nbsp; [**🧩 Workflows & Packs**](Workflows_and_Skill_Packs_Guide.md) &nbsp;•&nbsp; [**❓ FAQ**](FAQ.md) &nbsp;•&nbsp; [**🏗️ Technical Specs**](../ARCHITECTURE.md)

</div>

---

## Quick Jump
1. [Storage & Interaction Map (What Lives Where)](#1-storage--interaction-map-what-lives-where)
2. [Chat Slash Commands & Manual Workflow Triggers](#2-chat-slash-commands--manual-workflow-triggers)
3. [MCP Tools Reference (`4` Tools & All Actions)](#3-mcp-tools-reference-4-tools--all-actions)
4. [Terminal CLI Reference (`python3 -m homunculus`)](#4-terminal-cli-reference-python3--m-homunculus)
5. [Installer, Upgrade & Pack Utility Scripts](#5-installer-upgrade--pack-utility-scripts)
6. [Lifecycle Hooks, Compaction Recovery & Environment Variables](#6-lifecycle-hooks-compaction-recovery--environment-variables)

---

## 1. Storage & Interaction Map (What Lives Where)

Homunculus separates its **read-only engine** from your **writable memory vault** and **disposable caches**, so every command below touches a clear, predictable surface.

```mermaid
flowchart LR
    User["Chat Triggers / CLI / Installer"] --> MCP["MCP Server or CLI (homunculus)"]
    User --> Hook["Lifecycle Hooks (homunculus/hook_fastpath.py + hook.py)"]
    MCP -->|"Read / Write Markdown"| Vault[("<memory_root>/ — Git-Backed Markdown")]
    MCP -->|"Auto-Index / Search"| FTS[(".cache/memory_fts.db — FTS5 + Vectors")]
    MCP -->|"Read-Only Checks / CoW"| Repo["Active Workspace Repo"]
    Hook -->|"Read Transcript / Guard"| Runtime["Installed Plugin Runtime (0444 CoreGuard)"]
    Hook -->|"Read / Write Offset State"| HState["~/.cache/homunculus/hook_state/"]
    Hook -.->|"Post-Compact Pointer"| Ledger["<artifact_dir>/scratch/working_ledger.md"]
```

| Surface / Path | Mutability | What Commands Interact With It |
| :--- | :--- | :--- |
| **Installed Plugin Runtime** (e.g., `~/.gemini/config/plugins/homunculus/`) | **Read-only (`0444`)** under `CoreGuard` | Updated only by `scripts/install.py` (`install.sh` / `install.ps1`). Guarded on every turn by `PreToolUse` (`CoreGuard`). |
| **Dynamic Memory Vault (`<memory_root>/`)** | **100% Writable** (Git-backed Markdown) | Read and written by `homunculus_memory` (`init`, `init_project`, `add`, `set_status`, `handoff`, `sync_tree`, `promote_principle`, `migrate`) and directly editable in Obsidian or any editor. |
| **FTS5 & Vector Cache (`<memory_root>/.cache/memory_fts.db`)** | **Disposable** (exclude from Git & sync) | Auto-synced by `kickstart`, `preflight`, `recall`, and `post-worktree-sync.sh`. Rebuilds cleanly from Markdown if deleted. |
| **Dated Handoffs (`<memory_root>/Handoffs/<Project>/`)** | **Append-only** dated Markdown (excluded from FTS5) | Written by `handoff`, listed by `list_handoffs`, and hydrated with drift checks by `kickstart`. |
| **Session Scratch Ledger (`<artifact_dir>/scratch/working_ledger.md`)** | **Conversation-scoped** ephemeral scratch | Optional manual multi-compact scratch (`<= 3 KB` flat file), surfaced once post-compact by `PreInvocation` only if modified since the prior compaction, and surveyed during manual session wrap-up. |
| **Quarantined Auxiliary Roots (`<memory_root.parent>/`)** | **Isolated outside FTS5** | `/problem-solve` scratch (`problem_solve/<Project>/`) and `/teach-me` briefs (`study_briefs/`) stay out of active recall until explicitly graduated or promoted. |
| **Local Runtime Caches (`~/.cache/homunculus/...`)** | **Disposable** host caches | `hook_state/` (`7`-day TTL per-conversation hook offset/debounce state), `weekly/` (per-vault Sunday→Monday cleanup baseline state), `receipts/` (per-repo VRF receipt-staleness cache), and `~/.cache/homunculus_audit/runs/` (spilled audit reports `> 4096` bytes and `> 20` items). |

---

## 2. Chat Slash Commands & Manual Workflow Triggers

Homunculus never silently mutates your memory vault or runs end-of-session wrap-ups behind your back. You invoke workflows directly in chat using either an **explicit slash command** or a **natural-language trigger**.

### 2.1 Explicit Slash Commands

| Slash Command | Pack | What It Does | What It Interacts With |
| :--- | :--- | :--- | :--- |
| **`/problem-solve`**<br>*(options: `resume <phase>`, `--serial`)* | `core` | Executes the 6-phase, 3-gate empirical debugging loop (foundation seed, deep root analysis, `>= 3` multi-angle designs, parallel CoW sandboxing, cross-cut synthesis, hardening re-test, and opt-in memory harvest). | Calls `problem_solve.py` (`--context-seed`, `--status`, `--sandbox-eval`, `--audit-diff`), loads `SUBSYSTEM-INVARIANTS`, uses `homunculus_sandbox` (`0` host mutations), runs `homunculus_audit` + `homunculus_verify`, stages scratch in `<memory_root.parent>/problem_solve/<Project>/`, and graduates verified Decision Records to `<memory_root>/Projects/<Project>/Decisions/`. |
| **`/teach-me`**<br>*(e.g., `/teach-me about "<X>" impact on "<Y>"`, optional `[fast]` / `[deep]`)* | `learning` | Generates a truth-verified `Brief+` engineering explanation inside a throw-away subagent so research bloat never enters your main work chat, then returns a Solid-Line Datasheet Card. | Calls `teach_brief.py` (`--context-seed`, `--redact-query`, `--verify`, `--attest-subagent`, `--promote`), reads active repo/memory sources read-only, writes quarantined briefs to `<memory_root.parent>/study_briefs/`, and verifies claims with `homunculus_verify`. |
| **`/voice-learn`** | `voice` | Compares an AI draft against your edited wording and persists the phrasing preference into your calibrated voice standard. | Diffs draft vs. revised prose, appends verified rules to `<memory_root>/Standards_and_Specs/Author_Voice_and_Cadence.md` (and optional `>= 60`-word exemplars to `Author_Voice_Verbatim_Exemplars.md`), and runs `homunculus_memory(action="audit")`. |

### 2.2 Manual Session & Core Workflow Triggers

These workflows are part of `--packs core` and activate when you ask for them in plain language (or at defined pre-edit / pre-commit milestones).

| Workflow / Trigger Phrase | Skill | What It Does | What It Interacts With |
| :--- | :--- | :--- | :--- |
| **Session Kickstart / Fork-Rewind**<br>*(e.g., `"Kickstart <Project>"` or `"Resume from <earlier handoff>"`)* | `session-handoff` | Runs Two-Phase Turn-1 hydration: loads the newest (or requested earlier) dated handoff, checks Git and memory drift since that checkpoint, reads the `Deep Context to Re-Read` shortlist, and pauses at a `2–5` question Restart Q&A before making edits. | Calls `homunculus_memory(action="list_handoffs")` + `action="kickstart"`, inspects `Handoffs/<Project>/`, `Projects/<Project>/<Project>.md`, `Tasks/<Entity>_Tasks.md`, and live `git status` / `git log`. |
| **Manual Session Wrap-Up & Lesson Harvest**<br>*(e.g., `"Wrap up and save a session handoff"` or `"Survey working_ledger.md for lessons and wrap up"`)* | `session-handoff` | **Manually triggered only.** Captures exact stopping state, folds `<artifact_dir>/scratch/working_ledger.md` (if present) into a verified dated handoff, and surveys the session + working ledger to propose **`1–3` candidate durable lessons** (`TRAP`, `DEAD-END`, `TRADE-OFF`, `WIN`) for **your explicit approval** before recording them. | Reads `git status`, `git rev-parse`, and `scratch/working_ledger.md` (if present). Calls `homunculus_memory(action="handoff")`, `homunculus_verify`, optional `action="sync_tree"`, and calls `action="add"` **only** on user-approved lessons. |
| **Optional Multi-Compact Scratch Ledger**<br>*(marathon sessions only — manual before `/compact` across `2–3+` compactions)* | `session-handoff` | **For marathon sessions only.** Writes one flat, overwritten `<artifact_dir>/scratch/working_ledger.md` (`<= 3 KB`: exact `file#L` anchors, dead-ends, receipts) in parallel with an existing tool call when extra anchor preservation is needed across multiple compactions. Skip on normal or single-compaction chats. | Writes `<artifact_dir>/scratch/working_ledger.md`. Surfaced **once** after compaction when `[HOMUNCULUS POST-COMPACT]` fires (strictly if modified since the prior compaction). |
| **Pre-Edit Radar**<br>*(before editing a load-bearing file)* | `project-memory` | Surfaces file-bound `pinned` `SUBSYSTEM-INVARIANTS`, `[TRAP]`s, and `[DEAD-END]`s before changes are made. | Calls `homunculus_memory(action="preflight", project=..., target_file=...)` against `.cache/memory_fts.db` and `<memory_root>/`. |
| **Memory Recall, Curation & Hygiene Pass**<br>*(e.g., `"Search memory for..."`, `"Archive LL-04"`, `"Promote this principle"`, `"Run a memory hygiene pass"`)* | `project-memory` | Retrieves ranked memories (`recall`), logs new lessons (`add`), pins or archives entries (`set_status`), promotes entity-free cleanroom laws (`promote_principle`), or runs a full structural + semantic staleness/poisoning hygiene pass with human-gated remediation. | Calls `homunculus_memory` (`recall`, `add`, `set_status`, `promote_principle`, `audit`, `sync_tree`), inspecting `Host_Runtime/`, `Projects/*/`, `Principles/`, `Profile/`, and `Standards_and_Specs/`, and refreshing `.cache/memory_fts.db`. |
| **Pre-Commit & Release Gate**<br>*(before `git commit` or `git push`)* | `pre-commit-gate` | Batches ordered `X -> Y -> Z` checks once per milestone: sandbox clearance, `sync_tree`, optional `session-handoff`, vault audit, repo docs audit, live staged secret/compartment scan, portability scan, and claim verification. | Calls `homunculus_memory` (`sync_tree`, `audit`), `homunculus_audit` (`repo_docs`, `boundary_staged`, `portability`), and `homunculus_verify`. Never runs `git push` without current-turn confirmation. |
| **Claim Verification**<br>*(when authoring or auditing specs, BOMs, or technical docs)* | `claim-verification` | Deterministically checks quantitative values, `[CALC]` math, and `#L` source citations against live files, producing a `VRF-<12hex>` receipt or flagging `[TBD: ...]`. | Calls `homunculus_verify` against live workspace files (`0` mutations to source files). |
| **Isolated CoW Dry-Run**<br>*(before running risky scripts, parsers, or migrations)* | `engineering-sandbox` | Executes commands inside a Copy-on-Write sandbox (`bwrap` on Linux, APFS clones on macOS, isolated copy + host SHA-256 check on Windows). | Calls `homunculus_sandbox` (`status`, `dry_run`), targeting a temporary isolated workspace copy (`0` live host mutations). |
| **Parallel Research & Skill Hygiene** | `subagent-orchestrator` / `skill-architect` | Fans out read-only research across scoped subagents with `#L` evidence anchors, or audits/builds new `SKILL.md` bundles without trigger collisions. | Uses read-only subagents and `skills/skill-architect/scripts/` hygiene checks. |

> [!IMPORTANT]
> **Why End-of-Session Lesson Harvest Stays Manual**
>
> Homunculus deliberately does **not** auto-write lessons from `working_ledger.md` on a background hook. Automatically promoting unreviewed scratch notes risks poisoning FTS5 recall across future chats, so `session-handoff` proposes `1–3` high-signal candidates during your manual wrap-up and writes to `<memory_root>/` only after you approve them.

---

## 3. MCP Tools Reference (`4` Tools & All Actions)

Homunculus exposes **4 focused JSON-RPC 2.0 stdio tools** (`homunculus/mcp_stdio.py`) with 1:1 parity to the terminal CLI.

### 3.1 `homunculus_memory` (`14` Actions)

When `memory_root` is omitted, `homunculus_memory` resolves `<memory_root>/` in order: explicit `memory_root` -> `.homunculus.json` discovered from `repo_path`/`repo`/`target_file` -> `HOMUNCULUS_MEMORY_ROOT` env var -> `.homunculus.json` or `./memory` from CWD -> last-resort `.homunculus.json` in your home directory (`Path.home()`) for workspace-less sessions.

| Action | Key Arguments | What It Does | Reads / Writes / Interacts With |
| :--- | :--- | :--- | :--- |
| **`init`** | `memory_root`, `mode` (`headless` \| `obsidian`, default `headless`) | Initializes a fresh dynamic memory vault (`README.md`, `Directory/`, `Profile/`, `Principles/`, `Standards_and_Specs/`, `Projects/`, `Tasks/`, `Handoffs/`, and optional `.obsidian/`). | **Writes** starter Markdown scaffold under `<memory_root>/` and builds `.cache/memory_fts.db`. |
| **`init_project`** | `project`, `entity`, `compartment` (default `private`), `repo_path` | Creates a project dossier (`<Project>.md`, `<Project>_Lessons_Learned.md`, `Quarantine/`) and registers the entity task umbrella. | **Writes** `<memory_root>/Projects/<Project>/`, `Tasks/<Entity>_Tasks.md`, and updates `Directory/` indexes. |
| **`kickstart`** | `project`, `handoff_file`, `query`, `target_file`, `char_budget` (default `8000`) | Builds the Turn-1 hydration packet: full untruncated latest (or selected) dated handoff, Git + embedded-memory `interim_changes` drift check, full `pinned_index` manifest, and optional `target_file` preflight or `query` recall (`target_file` takes precedence if both are set). | **Reads** `<memory_root>/`, `Handoffs/<Project>/`, and runs read-only `git` drift checks against `hub.local_path`. **Refreshes** `.cache/memory_fts.db`. |
| **`preflight`** | `project`, `target_file`, `char_budget` (default `8000`) | Pre-edit radar that weights file-bound invariants, `[TRAP]`s, and `[DEAD-END]`s (`2.4x` exact path / `1.8x` basename overlap boost). | **Reads** `<memory_root>/` + `.cache/memory_fts.db` (plus optional `/v1/embeddings` if enabled). Zero Markdown mutations. |
| **`recall`** | `query`, `project`, `entity`, `include_archived`, `compact` (bool), `top_k`, `char_budget` (default `8000`) | Entity-isolated FTS5 (+ optional CPU Nomic RRF) search. Returns full bodies by default with shelf-aware caps (`1200` chars action shelves, `900` chars `hub`/`standards`/`profile`), Markdown-aware truncation (`truncated: bool`), and up to `6` pipe-delimited `overflow_index` handles (`0.35` tail-score floor). Pass `compact=True` (default `top_k=20` vs. `8`) for `N=0` inventory probes (`results: []`, `index: [...]`). | **Reads** `<memory_root>/`, `.cache/memory_fts.db`, and optional `/v1/embeddings` endpoint (falls back silently to pure FTS5 if offline). Zero Markdown mutations. |
| **`add`** | `project`, `title`, `symptom`, `root_cause`, `guardrail`, `status` (`active`), `archetype` (`TRAP`\|`DEAD-END`\|`TRADE-OFF`\|`WIN`\|`NOTE`), `scope` (`global`), `files` | Allocates the next lesson ID and appends a structured gravity-weighted lesson to the project's active lesson book. | **Writes** `<memory_root>/Projects/<Project>/<Project>_Lessons_Learned.md` (paginating overflow volumes when needed) and refreshes `.cache/memory_fts.db`. |
| **`set_status`** | `project`, `lesson_id`, `status` (`pinned`\|`active`\|`archived`), `reason` | Changes a lesson's gravity state (`pinned` `1.50x`, `active` `1.00x`, `archived` `0.0x` default / `0.85x` opt-in). | **Edits** the target lesson's Markdown block in `<memory_root>/Projects/<Project>/` and updates `.cache/memory_fts.db`. |
| **`handoff`** | `project`, `title`, `summary`, `body` or `body_file` (`<= 512 KB`), `next_steps`, `head_sha`, `vrf_receipt`, `memory_anchors`, `referenced_files` | Writes a dated Markdown handoff file verbatim, normalizes `summary` (`<= 140` chars), auto-extracts embedded `memory_anchors` and `referenced_files`, and updates the project hub's `SESSION-HANDOFF` pointer + `repo_head_sha`. | **Writes** `<memory_root>/Handoffs/<Project>/YYYY-MM-DD_HHMM_<slug>.md` (excluded from FTS5) and updates `<memory_root>/Projects/<Project>/<Project>.md`. |
| **`list_handoffs`** | `project`, `limit` (default `20`, `0` for all) | Lists available dated handoffs newest-first with `summary`, `vrf_receipt`, `total_handoffs`, and `truncated` metadata for forking or rewinding. | **Reads** `<memory_root>/Handoffs/<Project>/` frontmatter. Zero mutations. |
| **`sync_tree`** | `project` (optional), `repo_path` (optional) | Refreshes a project hub's `AUTO-TREE` block and `head_sha` / `tree_hash`, or rebuilds `Directory/` master indexes when `project` is omitted. | **Reads** repo Git tree, and **writes** `<memory_root>/Projects/<Project>/<Project>.md` or `<memory_root>/Directory/`. |
| **`audit`** | `memory_root` (optional) | Runs non-blocking vault hygiene checks: writable permissions, cross-entity links (including relative `../`, Windows `\`, and Obsidian `[[wikilinks]]`), cleanroom bleed in `Principles/`, and FTS5 index stats. | **Reads** `<memory_root>/` and refreshes `.cache/memory_fts.db`. Zero Markdown mutations. |
| **`weekly_cleanup`** | `ack` (bool, default `false`), `memory_root` (optional) | Zero-daemon weekly (Sunday→Monday ISO-week) read-only cleanup gate. Default returns pending `changed_files` since last baseline plus read-only structural findings; `ack=True` clears the weekly reminder and stamps a fresh baseline until next Monday. | **Reads** `<memory_root>/` (`0` SQLite opens, `0` vault writes); stores keyed state under `~/.cache/homunculus/weekly/`. |
| **`promote_principle`** | `title`, `context`, `rule`, `archetype` (`TRAP`\|`DEAD-END`\|`TRADE-OFF`\|`WIN`), `scope` (`global`) | Promotes a domain-general engineering law into `Principles/Engineering_Principles.md`. Halts with `[PRINCIPLE_ENTITY_BLEED_BLOCKED]` if client/entity names, project tokens, or local paths appear. | **Reads** entity/project registry; **writes** `<memory_root>/Principles/Engineering_Principles.md` and refreshes `.cache/memory_fts.db`. |
| **`migrate`** | `dry_run` (bool), `memory_root` | Inspects or migrates a legacy `v0.3.8` memory vault to v2 Markdown-first dynamic memory. | **Reads** vault (`dry_run=True`), or **updates** vault layout and rebuilds `.cache/memory_fts.db`. |

### 3.2 `homunculus_verify`

| Tool | Required & Optional Arguments | What It Does | Reads / Writes / Interacts With |
| :--- | :--- | :--- | :--- |
| **`homunculus_verify`** | `target` (req), `sources` (req list), `repo_root`, `no_cache` (bool), `fail_on_tbd` (bool), `strict_provenance` (bool), `write_repo_manifest` (bool) | Deterministically verifies quantitative literals, `[CALC]` dimensional math, Markdown table `(qty, noun)` pairs, Git SHAs, 24-byte PNG `IHDR` dimensions, and verbatim `#L` citations against live sources. Emits a cryptographic `VRF-<12hex>` receipt, records target/source hashes to the outside-repo receipt cache (`~/.cache/homunculus/receipts/`) and optionally cleanroom `.homunculus/receipts.json`, or blocks unbacked claims / speculative `[TBD]` guesses. | **Reads** `target` and `sources` (excludes `Quarantine/`, `*_Lessons*.md`, and frontmatter as ground truth). **Caches** pure-JSON `SourceIndex` (skipped when `no_cache=True`) and records receipt staleness metadata (fail-open on `EROFS`). Zero edits to target or source files. |

### 3.3 `homunculus_audit` (`7` Modes)

If an audit returns more than `20` items and exceeds `4096` bytes, `homunculus_audit` returns the top `20` highest-severity items inline (`truncated_inline: true`) and spills the complete JSON report to `~/.cache/homunculus_audit/runs/` (or `HOMUNCULUS_AUDIT_CACHE_DIR`).

| Mode | Key Arguments | What It Does | Reads / Writes / Interacts With |
| :--- | :--- | :--- | :--- |
| **`boundary_worktree`** | `repo`, `safety_config` | Live scan of tracked/untracked workspace files across UTF-8/16/32 and ZIP XML docs (`.xlsx`, `.docx`, `.3mf`) for secrets, private keys, hidden Unicode BiDi/Tag spoofing, and cross-compartment leaks. | **Reads** workspace repo and `homunculus_safety.json` (never cached). Zero repo mutations. |
| **`boundary_staged`** | `repo`, `safety_config` | Same fail-closed secret and compartment scan strictly against Git staged blobs (`git diff --cached`), built for `pre-commit-gate`. | **Reads** Git index blobs and `homunculus_safety.json` (never cached). |
| **`boundary_paths`** | `paths` (list), `safety_config` | Runs the live boundary and secret scanner against an explicit list of file paths. | **Reads** specified files and `homunculus_safety.json`. |
| **`portability`** | `repo` | Pure-stdlib Python `ast` and path scanner confirming public/cleanroom repos contain zero hardcoded OS user paths and zero top-level third-party `pip` imports. | **Reads** repository source files (skips `.cache/`). Zero mutations. |
| **`memory_hygiene`** | `memory_root` | Same non-blocking vault hygiene linter as `homunculus_memory(action="audit")`. | **Reads** `<memory_root>/`. Zero mutations. |
| **`repo_docs`** | `repo` | Delegates to the optional `studio` pack's `audit_repo_docs.py` to check UTF-8 encoding, relative Markdown/HTML links, GitHub alert syntax, and showcase image formatting. | **Reads** Markdown and image assets in `repo`. Zero mutations. |
| **`vrf_staleness`** | `repo` | Checks recorded `VRF-<12hex>` receipts across `~/.cache/homunculus/receipts/`, opt-in cleanroom `.homunculus/receipts.json`, and inline `Source Hashes:` footers for `STALE_SOURCE`, `STALE_TARGET`, `ORPHANED_SOURCE`, `UNRESOLVED_TBD`, or `FORGED_RECEIPT`. | **Reads** repo files and receipt registries (zero mutations). |

### 3.4 `homunculus_sandbox` (`2` Modes)

| Mode | Key Arguments | What It Does | Reads / Writes / Interacts With |
| :--- | :--- | :--- | :--- |
| **`status`** | *(none)* | Probes available Copy-on-Write sandbox backends on the current OS (`bwrap` on Linux, APFS clones on macOS, isolated copy on Windows). | Read-only system probe (`PATH` / OS capability check). |
| **`dry_run`** | `target_dir`, `command` (argv list), `timeout_s` (default `120`) | Clones or binds `target_dir` into an isolated temporary CoW sandbox, executes `command`, verifies zero host mutations via SHA-256 checks, and emits an `SBX-...` receipt. | **Reads** `target_dir` and **writes** only inside a temporary sandbox dir (cleaned up after run), leaving **0** mutations on live host files. |

---

## 4. Terminal CLI Reference (`python3 -m homunculus`)

Every MCP capability is available directly from your terminal using pure Python `3.10+` stdlib (plus `uvx homunculus-mcp` for standalone PyPI stdio MCP execution).

```bash
# Runtime diagnostics & server entrypoints
python3 -B -m homunculus version
python3 -B -m homunculus status [--cwd <dir>] [--json]
python3 -B -m homunculus mcp          # Warm JSON-RPC 2.0 stdio MCP server
python3 -B -m homunculus hook         # Client hook stdin dispatcher

# Memory engine (pass --memory-root <dir> and/or --json before the subcommand)
python3 -B -m homunculus memory [--memory-root <dir>] [--json] init [--mode headless|obsidian]
python3 -B -m homunculus memory init-project --project <P> --entity <E> [--compartment private] [--repo-path <path>]
python3 -B -m homunculus memory kickstart --project <P> [--query <q>] [--preflight <file>] [--handoff-file <f>] [--budget 8000]
python3 -B -m homunculus memory preflight --project <P> --file <path> [--budget 8000]
python3 -B -m homunculus memory recall "<query>" [--project <P>] [--entity <E>] [--include-archived] [--compact] [--top-k <N>] [--budget 8000]
python3 -B -m homunculus memory add --project <P> --title <T> --symptom <S> --root-cause <R> --guardrail <G> [--status active] [--archetype TRAP] [--scope global] [--files <f1> ...]
python3 -B -m homunculus memory set-status --project <P> --lesson-id <ID> --status pinned|active|archived [--reason <why>]
python3 -B -m homunculus memory handoff --project <P> [--summary "<1-line>"] [--body-file <draft.md>] [--title <T>] [--next <s1> ...] [--head-sha <sha>] [--vrf-receipt <VRF>] [--anchors <id1> ...] [--ref-files <f1> ...]
python3 -B -m homunculus memory list-handoffs --project <P> [--limit 20]
python3 -B -m homunculus memory sync-tree [--project <P>] [--repo-path <dir>]
python3 -B -m homunculus memory audit
python3 -B -m homunculus memory weekly-cleanup [--ack]
python3 -B -m homunculus memory promote-principle --title <T> --context <C> --rule <R> [--archetype TRAP] [--scope global]
python3 -B -m homunculus memory migrate [--dry-run] [--no-agents-update]

# Claim verifier, safety auditor & CoW sandbox
python3 -B -m homunculus verify --target <doc.md> --sources <src1> [<src2> ...] [--repo-root <dir>] [--no-cache] [--fail-on-tbd] [--strict-provenance] [--write-repo-manifest]
python3 -B -m homunculus audit boundary-worktree|boundary-staged|boundary-paths|portability|memory-hygiene|repo-docs|vrf-staleness [--repo .] [--paths <p1> ...] [--safety-config <cfg.json>] [--memory-root <dir>]
python3 -B -m homunculus sandbox status
python3 -B -m homunculus sandbox dry-run --target-dir <dir> --cmd <arg1> [<arg2> ...] [--timeout 120]
```

> [!TIP]
> **CLI vs. MCP Naming Detail**
>
> MCP tool actions use underscores (`init_project`, `set_status`, `list_handoffs`, `sync_tree`, `promote_principle`, `boundary_staged`, `dry_run`), while CLI subcommands use hyphens (`init-project`, `set-status`, `list-handoffs`, `sync-tree`, `promote-principle`, `boundary-staged`, `dry-run`). Both invoke the exact same Python backend functions.

---

## 5. Installer, Upgrade & Pack Utility Scripts

### 5.1 Installer Flags (`install.sh` / `install.ps1` / `scripts/install.py`)

`install.sh` (Linux/macOS) and `install.ps1` (Windows PowerShell, which skips Microsoft Store Python alias stubs) are thin wrappers around `scripts/install.py`.

| POSIX / `install.py` Flag | PowerShell (`install.ps1`) | Default | What It Does & What It Touches |
| :--- | :--- | :--- | :--- |
| `--client antigravity\|claude\|cursor\|generic` | `-Client` | `antigravity` | Selects target AI client plugin, hooks, rules, and MCP config layout. |
| `--packs core,studio,hardware,learning,voice\|all` | `-Packs` | `core` | Chooses modular skill packs (`core` is always included first). |
| `--target <dir>` | `-TargetDir` | Client default | Overrides the plugin installation destination directory. |
| `--workspace <dir>` | `-Workspace` | *(none)* | Optional workspace root for exporting Cursor `.mdc`, Claude `.claude/rules`, or generic `AGENTS.md`. |
| `--python <path>` | `-PythonBin` | Auto-detected `3.10+` | Pins the Python interpreter written into client hook and MCP configs. |
| `--inspect` | `-Inspect` | `false` | Read-only JSON inventory of repo provenance and installed Homunculus clients (`0` disk writes). |
| `--sync-installed` | `-SyncInstalled` | `false` | Re-syncs every detected Homunculus client install in place, preserving recorded packs and Python paths. |
| `--upgrade` | `-Upgrade` | `false` | Upgrades an existing client install cleanly. |
| `--uninstall` | `-Uninstall` | `false` | Removes Homunculus plugin files and client wiring cleanly (never deletes `<memory_root>/`). |
| `--dry-run` | `-DryRun` | `false` | Previews planned installs, upgrades, or uninstalls with zero file mutations. |
| `--check` | `-Check` | `false` | Verifies Python `>= 3.10` and package readiness only. |
| `--dev` | `-Dev` | `false` | Maintainer mode: skips `0444` read-only lock and disables `CoreGuard`. |
| `--clean-legacy-symlinks` | `-CleanLegacySymlinks` | `false` | Removes legacy `v0.3.8` `~/.gemini/config/{rules,skills}` symlinks pointing into Homunculus. |
| `--json` | `-Json` | `false` | Emits machine-readable JSON output. |

> [!IMPORTANT]
> **Post-Upgrade Reload Behavior (`Hooks` vs. `MCP Server`)**
>
> After running `scripts/install.py` (or `--sync-installed`), **hooks (`hook_fastpath.py` / `hook.py`) and skills (`SKILL.md`) take effect on the very next turn** because they load fresh from disk. Because AI clients like Antigravity share one long-lived `homunculus` stdio MCP process across conversations, **restart your AI client (or reload the MCP server) after upgrading** so the running MCP server picks up new `mcp_stdio.py` tools, parameters, and recall behavior.

### 5.2 Modular Pack & Core Utility Scripts

Registered pack scripts (`homunculus/packs/__init__.py`) and core workflow runners are explicitly allowed through `CoreGuard` when invoked from the installed plugin directory.

| Script | Pack | What It Does | Interacts With |
| :--- | :--- | :--- | :--- |
| `skills/core/problem-solve/scripts/problem_solve.py` | `core` | Seeds `SUBSYSTEM-INVARIANTS`, audits candidate diffs (`--audit-diff`), and runs parallel CoW sandbox matrices (`--sandbox-eval`). | `<memory_root>/`, `<memory_root.parent>/problem_solve/`, `homunculus_sandbox`. |
| `skills/packs/studio/doc-and-card-studio/scripts/audit_repo_docs.py` | `studio` | Validates UTF-8, relative Markdown/HTML links, GitHub alerts, and image card formatting (also exposed via `homunculus_audit(mode="repo_docs")`). | Target repository `.md` and image files (read-only). |
| `skills/packs/studio/doc-and-card-studio/scripts/format_image.py` | `studio` | Inspects PNGs (`--inspect`) or formats `#FFFFFF` rounded-corner drop-shadow cards (lazy optional `Pillow`/`numpy`). | Input image(s) and explicit `-o` output path. |
| `skills/packs/studio/visual-studio/scripts/render_diagram.py` | `studio` | Renders collision-checked publication engineering SVGs (and optional 300 DPI PNGs) from palettes and blueprints. | `templates/diagrams/` palettes/blueprints and target SVG/PNG output. |
| `skills/packs/hardware/hardware-cad-inspector/scripts/inspect_hardware_ecosystem.py` | `hardware` | Pure-stdlib STEP/STL bounding boxes, closed-mesh volumes, STEP/STL parity, and Klipper `.cfg` pinout extraction. | CAD `.step`/`.stl` and `.cfg` files (read-only). |
| `skills/packs/learning/teach-me/scripts/teach_brief.py` | `learning` | Cold-start routing seed, outbound web query redaction (`--redact-query`), `Brief+` verification, subagent attestation, and promotion (`--promote`). | `<memory_root>/` (read-only until `--promote`) and `<memory_root.parent>/study_briefs/`. |
| `skills/packs/voice/author-voice-cadence/scripts/extract_voice_cadence.py` | `voice` | Pure-stdlib stylometric extractor measuring sentence length bands, burstiness, connectors, and contraction ratios across author corpora. | `--inbox` corpus files and `--output` telemetry report. |

---

## 6. Lifecycle Hooks, Compaction Recovery & Environment Variables

### 6.1 Editor Lifecycle Hooks (`homunculus/hook_fastpath.py` + `homunculus/hook.py`)

Wired automatically by `scripts/install.py` via `plugin/hooks.json.template` (Antigravity) and `plugin/claude_hooks.json.template` (Claude Code) with a `5`-second hook timeout.

| Hook Event | Trigger / Matcher | What It Does | State & Markers Emitted |
| :--- | :--- | :--- | :--- |
| **`SessionStart`** | New session or compaction boundary | On Claude Code, prints the 1-line status banner (including on `source="compact"` without re-triggering the weekly cleanup notice). On Antigravity, sets `pending_notice` in hook state and defers display cleanly to `PreInvocation`. | Updates per-conversation JSON state under `~/.cache/homunculus/hook_state/` (`7`-day TTL prune). |
| **`PreInvocation`** | Every user turn (Antigravity) | Emits `HOMUNCULUS=READY (v...) \| Memory: ... \| Packs: ... \| CoreGuard: ON` once on Turn 1, after every compaction, or if config changes. On Turn 1 of fresh conversations only, checks the zero-SQLite weekly cleanup state (`weekly_cleanup`) and stateless handoff-staleness watchdog (`check_handoff_staleness`) without scanning mid-chat. Incrementally scans newly appended JSONL transcript bytes (with progressive backward tail windows `256 KB` -> `1 MB` -> `4 MB` and zero JSON parsing on normal turns) strictly for `CHECKPOINT` / `compact_boundary` markers. | Emits **`[HOMUNCULUS WEEKLY CLEANUP]`** once on Turn 1 of fresh chats when Monday rolls over with changed files or structural issues (until cleared via `weekly_cleanup(ack=True)`), and **`[HOMUNCULUS HANDOFF STALE]`** / **`[HOMUNCULUS HANDOFF MISSING]`** once on Turn 1 when the active repo `HEAD` drifted past the newest handoff or uncommitted files aged past threshold. Re-emits **`HOMUNCULUS=READY`** after compaction, and appends **`[HOMUNCULUS POST-COMPACT]`** once strictly if `<artifact_dir>/scratch/working_ledger.md` exists, is non-empty, and was modified after the prior compaction. |
| **`PreToolUse`** (`CoreGuard`) | File-mutating tools (`edit_file`, `write_file`, `Edit`, `Write`, etc.) and shell tools (`run_command`, `Bash`) | Blocks ad-hoc edits or shell mutations targeting the installed `0444` Homunculus plugin directory (`[HOMUNCULUS_CORE_GUARD]`). Explicitly allows single verified `scripts/install.py` runs, installed pack scripts, and all `<memory_root>/` edits. | Read-only check against `.homunculus-manifest.json`. Zero disk mutations. |

> [!TIP]
> **Marathon Sessions Only (`scratch/working_ledger.md`)**
>
> You do **not** need `scratch/working_ledger.md` for normal or single-compaction chats — native client compaction plus manual end-of-session `session-handoff` already covers them at zero extra token cost. Reserve `scratch/working_ledger.md` strictly for **marathon multi-compaction sessions** (`2–3+` compactions in one thread) where you manually want exact `file#L` anchors, dead-ends, or receipts handed back after `/compact`.

### 6.2 Optional Git Hook Templates (`templates/hooks/`)

| Template | Git Hook | What It Does |
| :--- | :--- | :--- |
| **`pre-commit.sh`** | `.git/hooks/pre-commit` | Runs live `homunculus.safety.scan_staged` (`boundary_staged`) before every commit (`--no-verify` is forbidden by Homunculus rules). |
| **`pre-push.sh`** | `.git/hooks/pre-push` | Runs live push-stdin boundary, remote-lock, and author-identity verification before anything leaves your workstation. |
| **`post-worktree-sync.sh`** | `.git/hooks/post-checkout` / `post-merge` | Non-blocking refresh of `.cache/memory_fts.db` after branch switches, merges, or rebases. |

### 6.3 Configuration Files & Environment Variables

| Config File / Env Variable | Role & Precedence |
| :--- | :--- |
| **`.homunculus.json`** | Workspace or home-directory config storing `memory_dir`, `memory_mode` (`headless` \| `obsidian`), and optional `embeddings` (`enabled`, `endpoint`, `model`, `timeout_s` default `5.0`). |
| **`.homunculus-manifest.json`** | Written inside the installed plugin root by `scripts/install.py` (`installed_root`, `packs`, `dev_mode`, `version`) so `CoreGuard` and `--sync-installed` know your exact setup. |
| **`homunculus_safety.json`** | Multi-compartment firewall policy (`private`, `public`, `cleanroom`, entity keywords, remote locks) — template at [`templates/homunculus_safety.example.json`](../templates/homunculus_safety.example.json). |
| **`HOMUNCULUS_CONFIG`** | Explicit path override for `.homunculus.json` (checked before CWD walk). |
| **`HOMUNCULUS_MEMORY_ROOT`** | Explicit `<memory_root>/` directory override (highest env precedence). |
| **`HOMUNCULUS_INSTALLED_ROOT`** | Explicit installed plugin root override for `status` and `CoreGuard`. |
| **`HOMUNCULUS_HOOK_STATE_DIR`** | Overrides the hook state directory (defaults to `~/.cache/homunculus/hook_state/` or `PLUGIN_DATA/hook_state/`). |
| **`HOMUNCULUS_AUDIT_CACHE_DIR`** | Overrides the spilled audit report directory (defaults to `~/.cache/homunculus_audit/runs/`). |
| **`HOMUNCULUS_RECEIPT_CACHE_DIR`** | Overrides the outside-repo VRF receipt-staleness cache directory (defaults to `~/.cache/homunculus/receipts/`). |
| **`HOMUNCULUS_PYTHON`** | Overrides the Python `3.10+` interpreter selected by `install.sh` and `install.ps1`. |

***
*Documentation prepared with AI editorial assistance • Engineered & maintained by [Alchemical-3D](https://github.com/Alchemical-3D).*
