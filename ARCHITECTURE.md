# Homunculus Release `r1.1.2` — Architecture, Engine-vs-Data & Module Map

## 1. Governing Priority Law & Core Pillars

Homunculus `r1.1.2` (`__version__ = "1.1.2"`) is a standalone, pure-Python `3.10+` stdlib AI co-engineering framework governed by one strict hierarchy:

> **`1. Accuracy & Truth > 2. Efficiency > 3. Data Safety > 4. Speed`**

| Governing Pillar | Architectural Contract in Homunculus `r1.1.2` |
| :--- | :--- |
| **Engine vs. Data Separation** | Installed runtime files under `~/.gemini/config/plugins/homunculus` *(or client equivalent)* lock read-only (`0444`) and are guarded by `PreToolUse` CoreGuard (`homunculus/hook_fastpath.py`). Your Git checkout and `<memory_root>/` stay **100% writable** at all times—zero `0444` locks on memory notes, zero sudo ceremonies. |
| **Dynamic Markdown + FTS5 (+ Opt-In Nomic RRF)** | Every project hub, invariant table, lesson, playbook, and standard is plain human-editable Markdown (Headless or Obsidian Vault mode). A disposable `.cache/memory_fts.db` SQLite FTS5 cache indexes changed files automatically (`< 5 ms` incremental sync, `< 10 ms` warm recall), with opt-in local `/v1/embeddings` RRF hybrid search (`nomic-embed-text-v1.5` asymmetric prefixes, adaptive cosine floor, query-first offline fail-fast). |
| **3-State Gravity & SQL Entity Isolation** | Memories live in three states: `pinned` (`1.5x` weight, always surfaced for active project/scope), `active` (`1.0x`, ranked by BM25 + optional RRF + archetype gravity `TRAP 1.25x > DEAD-END 1.15x > TRADE-OFF 1.05x > WIN 1.00x > NOTE 0.95x`), and `archived` (`0.0x` default recall weight, `0.85x` if explicitly queried with `include_archived=True`). SQL queries strictly isolate by `entity:` plus the `shared` cleanroom shelf (`Principles/`, `Host_Runtime/`, `Profile/`). |
| **4-Tool MCP = 1:1 CLI Parity** | `homunculus/mcp_stdio.py` exposes `4` orthogonal tools (`homunculus_memory`, `homunculus_verify`, `homunculus_audit`, `homunculus_sandbox`) over pure-stdlib JSON-RPC 2.0 stdio with `16 MiB` frame caps (both `Content-Length` and NDJSON), mirroring `python3 -B -m homunculus <memory|verify|audit|sandbox>` 1:1. |
| **Closed-World Deterministic Verification** | `homunculus_verify` indexes primary workspace sources (Markdown tables, `.cfg`, `.json`, live `git rev-parse` SHAs, `24`-byte PNG `IHDR` dimensions) and checks quantitative claims, `[CALC]` math, and `#L` line anchors without relying on LLM judgment—issuing `VRF-<12hex>` receipts and enforcing `[TBD: ...]` for missing data. |
| **Standalone Namespace Isolation** | Ships a lean always-on rule (`plugin/rules/AGENTS.md`, `<= 3500` bytes, zero frontmatter, auto-injected by Antigravity + exported to `~/.claude/rules/homunculus.md` on Claude Code and `.cursor/rules/homunculus.mdc` on Cursor), `8` Core skills (including `session-handoff` and `problem-solve`), `4` Optional packs (`studio`, `hardware`, `learning`, `voice`), isolated `homunculus-guard` hook key, and `homunculus` MCP server key—zero coupling to any sibling plugin. |

---

## 2. Three-Layer Storage & Mutability Map

| Layer | Location | Mutability | Protection / Indexing |
| :--- | :--- | :--- | :--- |
| **Source Repository** | `<repo_root>/` | `100%` Writable | Standard Git checkout (`homunculus/`, `skills/`, `plugin/`, `scripts/install.py`, `tests/`). |
| **Installed Runtime** | `~/.gemini/config/plugins/homunculus` *(client-specific)* | Read-Only (`0444`) | `PreToolUse` CoreGuard (`homunculus/hook_fastpath.py`) blocks ad-hoc edits, symlink/env-var/newline-chain bypasses, and unverified scripts; upgrades run exclusively via single, unchained `scripts/install.py` invocations. |
| **Dynamic Memory** | `<memory_root>/` | `100%` Writable | Git-backed Markdown (Headless or Obsidian) + disposable `.cache/memory_fts.db` FTS5 cache + opt-in local vector cache (`chunks_vec`). |

---

## 3. MCP Tools & 1:1 CLI Surface

| MCP Tool | CLI Equivalent | Actions / Modes |
| :--- | :--- | :--- |
| **`homunculus_memory`** | `python3 -B -m homunculus memory ...` | `14` actions: `kickstart`, `preflight`, `recall`, `add`, `set_status`, `handoff`, `list_handoffs`, `sync_tree`, `audit`, `weekly_cleanup`, `promote_principle`, `migrate`, `init`, `init_project` |
| **`homunculus_verify`** | `python3 -B -m homunculus verify ...` | Deterministic quantitative, dimensional `[CALC]`, and `#L` citation verifier (`VRF-<12hex>` receipt + registry stamping) |
| **`homunculus_audit`** | `python3 -B -m homunculus audit ...` | `7` modes: `boundary_staged`, `boundary_worktree`, `boundary_paths`, `portability`, `memory_hygiene`, `repo_docs`, `vrf_staleness` |
| **`homunculus_sandbox`** | `python3 -B -m homunculus sandbox ...` | `2` modes (`status`, `dry_run`): Cross-OS Copy-on-Write (`bwrap` hardened namespaces -> macOS APFS clone -> isolated `copytree` + host SHA-256 verification) |

---

## 4. Acyclic Layered DAG & Module Map (`Pure Python 3.10+ Stdlib`)

Every module in `homunculus/` participates in a **strictly acyclic layered DAG** (Layers `0` through `3`: `0` import cycles, `0` `sys.modules` reverse-layer writes, `0` dynamic `load_engine_module` indirection, `0` cross-module private `_*` production imports, enforced permanently by `tests/test_architecture_invariants.py`):

### Layer 0 — Zero-Heavy-Import Leaves

| Module | Responsibility |
| :--- | :--- |
| `homunculus/config.py` | Workspace `.homunculus.json` discovery, manifest loader, `resolve_workspace_config`, pack registry (`VALID_PACKS`, `PACK_SKILLS`) |
| `homunculus/fs_io.py` | Path normalization (`norm_slash_path`), symlink/junction detection, retry-safe atomic writes (`atomic_write_json`), pruned `os.walk` (`iter_files_pruned`), cross-OS `acquire_file_lock` |
| `homunculus/text_utils.py` | Canonical YAML frontmatter parsing (`parse_frontmatter_full`), `yaml_quote`, `update_frontmatter_fields`, marker-block replacement (`replace_last_marker_block`), `WIKILINK_RE` |
| `homunculus/shell.py` | Zero-`subprocess` cross-OS shell quoting/tokenizing (`split_shell_tokens`, `shell_join`, `looks_like_windows_path`, `ensure_utf8_stdio`, lazy `shlex`) |
| `homunculus/proc_utils.py` | Hardened `subprocess.run` wrappers (`run_subprocess_safe`, `run_git`, `git_head_sha`) with `stdin=DEVNULL` and explicit timeouts |
| `homunculus/ast_utils.py` | Shared AST import/call inspection primitives for portability & invariant verification |
| `homunculus/hook_state.py` | Zero-heavy-import CoreGuard path/command evaluator, bounded `4 MiB` stdin reader, stateless EROFS-safe hook state persistence, and session banner formatter |
| `homunculus/mcp_schemas.py` | Pure-data MCP tool JSON schemas (`get_tool_definitions`) and `STANDALONE_INSTRUCTIONS` (`initialize.instructions`) |

### Layer 1 — Domain Engines

| Package / Module | Responsibility |
| :--- | :--- |
| `homunculus/memory/store.py` | Writable Markdown vault CRUD, 3-state gravity (`pinned`/`active`/`archived`), `SUBSYSTEM-INVARIANTS` & lesson chunk parsing (single-pass optional `text=`) |
| `homunculus/memory/handoffs.py` | Dated `Handoffs/<Project>/` writer (`save_handoff`), listing/resolution (`list_handoffs`, `resolve_handoff_file`, `read_handoff_file`), and zero-SQLite `check_handoff_staleness` |
| `homunculus/memory/hygiene.py` | Zero-SQLite structural vault linter (`scan_vault_files`), `audit_vault`, and cleanroom `promote_principle` |
| `homunculus/memory/weekly.py` | Zero-daemon, zero-SQLite Sunday-to-Monday `check_weekly_cleanup` / `ack_weekly_cleanup` gate |
| `homunculus/memory/fts_index.py` | Disposable SQLite FTS5 indexer (`.cache/memory_fts.db`, pruned `os.walk`, single-pass sync, Porter+Unicode61, `chunks_vec`) |
| `homunculus/memory/embeddings.py` | Opt-in local `/v1/embeddings` client (`nomic-embed-text-v1.5` asymmetric prefixes, adaptive cosine floor, RRF merge, offline fail-fast) |
| `homunculus/memory/tree.py`, `migrate.py` | Pruned-walk `AUTO-TREE` + `Directory/` index generator (`sync_project_tree`, `sync_directory_indexes`) and non-destructive `v0.3.8` migration (`migrate_vault`) |
| `homunculus/claims/constants.py`, `provenance.py`, `index.py`, `calc.py`, `transcript.py`, `registry.py` | Decomposed closed-world claim verifier: `27` `QUALIFIER_GROUPS`, Markdown-only quarantine zones, `GitWorktreeCache`, C-speed bounded alnum token matching + pure-JSON `SourceIndex` cache, `[CALC]` AST dimensional evaluator, subagent transcript attestation, and memoized `VRF-<12hex>` staleness registry |
| `homunculus/safety/policy.py`, `decoder.py`, `scanner.py`, `git_adapter.py`, `portability.py` | Lock-free per-call `BoundaryPolicy` compartment resolver, multi-encoding (`UTF-8/16/32` + NUL-poisoned text) & anti-zip-bomb ZIP XML decoder, diff-injection-hardened secret/BiDi/PII scanner, chunked streaming git staged/push/worktree adapters (with historical deleted/overwritten blob, evil-merge `--cc`, and annotated-tag inspection), and pruned-walk AST portability auditor |
| `homunculus/sandbox/cow.py`, `transcript.py`, `ab_eval.py` | Cross-OS Copy-on-Write (`bwrap` hardened namespaces / macOS APFS / isolated `copytree`) backend, `transcript_full.jsonl` truncation gate, and A/B fault-signature evaluator |

### Layer 2 — Orchestration, Public Facades & Pack Runtime

| Module | Responsibility |
| :--- | :--- |
| `homunculus/memory/recall.py`, `kickstart.py`, `gateway.py`, `__init__.py` | Gravity-weighted FTS5+RRF `recall`, single-sync `kickstart` + `preflight` orchestration, public `memory.gateway` SDK, and package facade |
| `homunculus/claims/auditor.py`, `verify.py`, `__init__.py` | Target claim auditing, safety/entity firewall enforcement, `verify_target` / `verify_multiple_targets` facade |
| `homunculus/safety/boundary.py`, `__main__.py`, `__init__.py` | Lock-free thread-safe `scan_staged` / `scan_worktree` / `scan_paths` facade, public `python3 -B -m homunculus.safety` pre-push CLI entrypoint, and lazy PEP 562 package exports (`0` eager `ast`/`portability` imports on hook invocations) |
| `homunculus/sandbox/cli_runner.py`, `runner.py`, `__init__.py` | Sandbox CLI worker (`-m homunculus.sandbox.cli_runner`) and public `sandbox_status` / `run_dry_run` facade |
| `homunculus/packs/__init__.py` | Public `PACK_SCRIPTS` registry and lazy optional pack script resolver (`studio`, `hardware`, `learning`, `voice`) |

### Layer 3 — Fast-Path Hooks, MCP Transport, CLI, Installers & Skill Scripts

| Surface / Module | Responsibility |
| :--- | :--- |
| `plugin/rules/AGENTS.md` | Always-on co-engineering rigor, accuracy, data safety, memory boundary & mandatory compact Project State Ledger rule (`<= 3500` bytes) |
| `homunculus/hook_fastpath.py`, `homunculus/hook.py` | Zero-heavy-import `PreToolUse` CoreGuard + warm `PreInvocation` fast-path entrypoint (`0` forbidden heavy imports: no `sqlite3`, `ast`, `urllib`, `subprocess`, `claims`, `safety`, `sandbox`, `memory`), lazily delegating cold `SessionStart` / compaction / Turn-1 notices to `homunculus/hook.py` |
| `homunculus/mcp_stdio.py`, `homunculus/__main__.py` | Lazy-importing pure-stdlib JSON-RPC 2.0 stdio MCP server (`16 MiB` frame cap, `4`-worker bounded pool, `body_file <= 512 KiB` symlink-safe reader) and unified CLI |
| `scripts/install.py`, `install.sh`, `install.ps1`, `scripts/check_docs_drift.py` | Cross-OS atomic installer wiring `hook_fastpath.py` across Linux/macOS/Windows (`--inspect`, `--sync-installed`, `--client`, `--packs`, `--upgrade`, `--uninstall`, `--dry-run`, `--clean-legacy-symlinks`) and release/parity drift guard |
| `skills/core/*` & `skills/packs/*` | `8` Core skills (incl. `problem_solve.py`) and `4` Optional packs (modularized `render_diagram.py`, `diagram_palettes.py`, `diagram_builder.py`; `teach_brief.py`, `teach_slugs.py`, `teach_attestation.py`; `audit_repo_docs.py`, `format_image.py`; `inspect_hardware_ecosystem.py`; `extract_voice_cadence.py`) |

---

## 5. Hard-Ceiling vs. Soft-Advisory Policy

Homunculus distinguishes **hard engineering/security ceilings** (locked permanently by `tests/test_architecture_invariants.py`, `tests/test_phase0_bug_fixes.py`, and `scripts/check_docs_drift.py`) from **soft advisory telemetry**:

- **Hard Ceilings (Fail-Closed):** Pure Python `3.10+` stdlib (`0` required pip deps across `homunculus/`, `scripts/`, `skills/`), CoreGuard `0444` read-only protection (`exit 2` / `deny`), `4` MCP tools = 1:1 CLI parity, `plugin/rules/AGENTS.md` `<= 3500` bytes with zero frontmatter, `server.json` description `<= 100` chars, `16 MiB` MCP frame / `4 MiB` hook stdin / `512 KiB` `body_file` caps, `0` forbidden heavy imports on `hook_fastpath.py`, `0` import cycles / `sys.modules` hacks / `load_engine_module` / cross-module private prod imports / dead imports, `stdin=DEVNULL` + `timeout=` on every production `subprocess.run`, and External Host Compatibility Contracts (`python3 -B -m homunculus.safety`, `templates/hooks/*`).
- **Soft Advisory Telemetry (Never Hard-Asserted):** Python source line counts (LOC) are tracked strictly as advisory telemetry—clean domain decomposition and craftsmanship take precedence over arbitrary file line-count caps.
