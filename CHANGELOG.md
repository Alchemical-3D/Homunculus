# Homunculus Changelog

All notable releases of **Homunculus** are documented here with a structured **Upgrade Impact** summary so end-users and their AI assistants (via [`HOMUNCULUS_UPDATE.md`](HOMUNCULUS_UPDATE.md)) can assess every update deterministically before touching disk.

---

## `Unreleased` *(Post-`r1.1.2` Context Efficiency, Weekly Hygiene & Doc Lint Hardening on `main`)*

| Upgrade Impact | Value |
| :--- | :--- |
| **Plugin Re-Sync Required** | **Yes** (`python3 -B scripts/install.py --sync-installed` updates hook/memory modules, `doc-and-card-studio`, `hardware-cad-inspector`, and `.homunculus-manifest.json`) |
| **Memory Migration Required** | **No** |
| **Embedding Re-Index Required** | **No** |
| **Breaking Changes** | **Internal Hook Shim Removed (`_boundary_engine.py`)** — replaced by public CLI entrypoint `python3 -B -m homunculus.safety` |
| **Migration Notes** | Existing `<memory_root>/` vaults, `.homunculus.json`, `homunculus_safety.json`, and sibling plugins remain untouched. Users who copied `templates/hooks/pre-push.sh` (or custom pre-push wrappers invoking `homunculus/safety/_boundary_engine.py`) must refresh their hook to invoke `python3 -B -m homunculus.safety --repo "$REPO_ROOT" --push-stdin ...` in lockstep with `--sync-installed`. |

### Added & Hardened
- **Context-Efficiency & Memory Recall (`homunculus/memory/recall.py`, `homunculus/hook.py`, `skills/core/project-memory/SKILL.md`)**:
  - Added progressive recall overflow (`overflow_index`), smart Markdown truncation, and a lean post-compact resync + marathon-only scratch ledger hook (`03d7c6e`, `c372b08`).
- **Commands & Reference Guide + Semantic Hygiene (`docs/Commands_and_Reference_Guide.md`, `scripts/check_docs_drift.py`, `homunculus/memory/hygiene.py`)**:
  - Added `docs/Commands_and_Reference_Guide.md`, wrap-up harvest + Semantic Memory Hygiene Pass documentation, and live command/action/pack parity guards in `scripts/check_docs_drift.py` (`387e1ac`, `a9ce5e7`).
  - Fixed hygiene rank-up, vector cache wipes, anchor boomerangs, and relative cross-entity bypasses (`4714892`).
- **Zero-Daemon Weekly Cleanup Gate & Sync Fixes (`homunculus/memory/hygiene.py`, `homunculus/hook.py`, `scripts/install.py`)**:
  - Added Sunday-to-Monday `weekly_cleanup` gate with unified cross-runner state path, content-hashed rollover diff, fail-closed `ack`, Turn-1 reminder, stale manifest `git_sha` refresh on `--sync-installed`, and isolated hook test caches (`c73c971`, `1fea60a`, `a13d9aa`).
- **GFM Alert & Bold-Header Blank-Line Spacing Lint (`skills/packs/studio/doc-and-card-studio/`, `skills/packs/hardware/hardware-cad-inspector/SKILL.md`)**:
  - Added deterministic `[LOAD-BEARING]` checks in `audit_repo_docs.py` for missing blank `>` lines after bold alert titles and missing blank lines after standalone bold headers, updated `doc_templates.md` and `SKILL.md`, and added pack runtime test coverage (`86` unit tests total).
- **Acyclic 4-Layer Architectural Rework, Bug Remediation & Hot-Path Efficiency Overhaul (`homunculus/`, `skills/`, `scripts/`, `tests/`)**:
  - **Correctness & Hard-Ceiling Fixes (`B1`–`B21`)**: Added `16 MiB` NDJSON frame cap, multi-header/EOF framing, JSON-RPC notification silencing, `BrokenPipeError` graceful exit, bounded `4`-worker thread pool, and symlink-safe `body_file` guard in `mcp_stdio.py`; fixed CLI `audit portability` non-zero exit code & `NOTE` archetype parity; preserved recorded `python_bin` in `install.sh`/`install.ps1` on `--sync-installed`/`--inspect`; removed legacy v0.3 anti-snoop `SystemExit` and fixed Python `# legacy` comment false quarantine in claim verification; fixed sandbox root depth & timeout handling, `fts_index` mtime commit persistence, Windows symlink handling, `19` missing `subprocess.run` timeouts, `render_diagram.py` input mutation/zero-weight/overflow bugs, and EROFS read-only `hook_state` fail-open isolation.
  - **Strict Acyclic 4-Layer DAG (`0` Cycles, `0` `sys.modules` Hacks, `0` `load_engine_module`, `0` Cross-Module Private Prod Imports)**: Extracted Layer-0 leaves (`fs_io`, `text_utils`, `shell`, `proc_utils`, `ast_utils`, `hook_state`, `mcp_schemas`), promoted public `homunculus.memory.gateway` & `PACK_SCRIPTS`, and decomposed monolithic engines into cohesive domain packages (`claims/{constants,provenance,index,calc,transcript,auditor,registry,verify}`, `safety/{policy,decoder,scanner,git_adapter,boundary,__main__,portability}`, `sandbox/{cow,transcript,ab_eval,cli_runner,runner}`, `memory/{store,handoffs,hygiene,weekly,fts_index,embeddings,recall,kickstart,tree,migrate,gateway}`, plus modular `visual-studio` and `teach-me` skill scripts). Removed legacy `_boundary_engine.py` shim and unreferenced `docs/images/homunculus_hero_card.png`.
  - **Pre-Push & Safety Red-Team Hardening (`homunculus/safety/`, `templates/hooks/pre-push.sh`)**: Added public `python3 -B -m homunculus.safety` CLI entrypoint (`homunculus/safety/__main__.py`) and hardened `templates/hooks/pre-push.sh` (worktree-safe `REPO_ROOT`, zero inline `-c`); closed `14` adversarial bypass/robustness vectors (`RT-01`–`RT-14`): strict SHA-1/SHA-256 OID validation & fail-closed stdin parsing, glob-safe `--remotes=` fallback, historical deleted/overwritten binary/UTF-16/Office/filename/symlink detection (`git log --raw --root --cc --no-abbrev -z` + `--full-index` OID tracking), evil-merge `--cc` scanning, chunked streaming `git cat-file --batch` (zero pipe deadlock, bounded >`16 MiB` binary drain, batched symlink reads), `--no-ext-diff --no-textconv` anti-RCE flags, removal of spoofable self-scanner path allowlists (`SELF_SCANNER_RELPATHS` / `_SELF_PORT_RELPATHS`), annotated-tag-to-blob/message & committer/empty-email checks, NUL-poisoned/NUL-padded text smuggling detection, diff-header `+++ /dev/null` spoofing protection, root `.env` `.lstrip("./")` bug fix (`normalize_relpath`), zero-subprocess locked-compartment fast fail, and lazy PEP 562 `homunculus.safety` exports (`-24%` loaded modules, `0` eager `ast`/`portability`/`zipfile`/`shutil` on hooks).
  - **Hot-Path Efficiency**: Split zero-heavy-import `homunculus/hook_fastpath.py` (`78` `sys.modules`, `0` forbidden heavy modules, `PreToolUse` `-33%` latency) and lazy-importing `mcp_stdio.py` (`-58%` import latency); replaced leading-lookbehind regex scans in `claims/index.py` with exact C-speed bounded alnum matching (`-43%` verify latency); added pruned `os.walk`, single-pass `fts_index` sync (`-67%` sync latency), single-sync `kickstart`->`preflight`->`recall`, and memoized `claims/registry.py` hashing.
  - **Permanent Invariant Locks & Drift Guard**: Added `tests/_test_compat.py`, `tests/test_architecture_invariants.py`, and `tests/test_safety_prepush_redteam.py` (`133` unit tests across `15` suites) and expanded `scripts/check_docs_drift.py` to enforce `AGENTS.md` budget/frontmatter, `HOMUNCULUS_UPDATE.md`, `install.ps1`, removed monolith/shim references, and live `unittest` count parity in `README.md`.

---

## `r1.1.2` — `2026-12-11` *(Public Beta — Release-First Onboarding, Rule Hardening & Automated Release Archives)*

| Upgrade Impact | Value |
| :--- | :--- |
| **Plugin Re-Sync Required** | **Yes** (`python3 -B scripts/install.py --sync-installed` updates `plugin/rules/AGENTS.md`, `skills/core/problem-solve/SKILL.md`, and `.homunculus-manifest.json`) |
| **Memory Migration Required** | **No** |
| **Embedding Re-Index Required** | **No** |
| **Breaking Changes** | **Internal Hook Shim Removed (`_boundary_engine.py`)** — replaced by public CLI entrypoint `python3 -B -m homunculus.safety` |
| **Migration Notes** | Existing `<memory_root>/` vaults, `.homunculus.json`, `homunculus_safety.json`, and sibling plugins remain untouched. Users who copied `templates/hooks/pre-push.sh` (or custom pre-push wrappers invoking `homunculus/safety/_boundary_engine.py`) must refresh their hook to invoke `python3 -B -m homunculus.safety --repo "$REPO_ROOT" --push-stdin ...` in lockstep with `--sync-installed`. |

### Added & Hardened
- **Release-First Onboarding & Web-Link Guard (`HOMUNCULUS_START_HERE.md`, `README.md`, `docs/Quick_Start_and_Setup_Guide.md`)**:
  - Added **Phase 0 — Official Release Acquisition & Web-Link Guard** to `HOMUNCULUS_START_HERE.md` so AI agents pointed at GitHub URLs never install directly off web pages or bleeding-edge `main` by default—instead resolving the latest published `rX.Y.Z` tag, acquiring it locally (tagged `git clone --branch r<ver>` or SHA-256 verified release archive), and performing a Two-Stage Handoff into the release checkout's own `HOMUNCULUS_START_HERE.md`.
  - Pinned fresh-install commands in `README.md` and `docs/Quick_Start_and_Setup_Guide.md` to `--branch r1.1.2` alongside GitHub Releases archive instructions and an explicit opt-in note for bleeding-edge `main`; reworked `Quick_Start_and_Setup_Guide.md` with a TL;DR top half and full AI-setup explainers underneath.
- **Installer Tag Provenance, Drift Gate & Reproducible Release Assets (`scripts/install.py`, `scripts/check_docs_drift.py`, `.github/workflows/publish-pypi.yml`)**:
  - Added `git_tag` (`git describe --tags --exact-match HEAD`) to `_probe_repo_git()` and `scripts/install.py --inspect` so tagged detached-HEAD checkouts explicitly report their exact release tag.
  - Extended `scripts/check_docs_drift.py` to enforce pinned `--branch r<ver>` tag parity in `README.md` & `Quick_Start_and_Setup_Guide.md` and the `Phase 0` guard in `HOMUNCULUS_START_HERE.md`.
  - Added a `release-assets` CI job in `.github/workflows/publish-pypi.yml` that builds deterministic `git archive` `.tar.gz`/`.zip` bundles plus `SHA256SUMS.txt` and attaches them to every published GitHub Release.
- **Core Rule & Skill Fixes (`plugin/rules/AGENTS.md`, `skills/core/problem-solve/SKILL.md`)**:
  - Restored the authoritative anti-sycophancy co-engineering contract in `plugin/rules/AGENTS.md` (`3,364 B`).
  - Fixed `skills/core/problem-solve/SKILL.md` to invoke the installed skill script path cleanly, backed by a new read-only E2E test and `git_tag` provenance test (`67` unit tests total).

---

## `r1.1.1` — `2026-12-07` *(Public Beta — Multi-Client Rule Delivery, Compact Ledger & Installer Hardening)*

| Upgrade Impact | Value |
| :--- | :--- |
| **Plugin Re-Sync Required** | **Yes** (`python3 -B scripts/install.py --sync-installed` migrates `rules/homunculus.md` → `rules/AGENTS.md`, activates the mandatory compact Project State Ledger, and refreshes Claude/Cursor/Generic rule delivery) |
| **Memory Migration Required** | **No** (existing v2 Markdown vaults remain untouched; `recall`, `preflight`, and `kickstart` now emit a first-class `ledger_memory_line`) |
| **Embedding Re-Index Required** | **No** |
| **Breaking Changes** | **None** |
| **Migration Notes** | Re-sync removes legacy `rules/homunculus.md` inside the installed plugin directory and replaces it with `rules/AGENTS.md` (`3,400 B`, read-only `0444`). Existing `<memory_root>/` vaults and sibling plugins (e.g., Apprentice `r1.1.1`) remain untouched. |

### Fixed & Hardened
- **Always-On Rule Auto-Injection Across Clients (`plugin/rules/AGENTS.md`, `scripts/install.py`, `homunculus/mcp_stdio.py`)**:
  - Replaced custom-named `plugin/rules/homunculus.md` with standard `plugin/rules/AGENTS.md` (`3,400 B <= 3,500 B`) so Antigravity auto-injects Homunculus rules on Turn 1 without silent manual-trigger drops.
  - Restored the mandatory compact Project State Ledger (`### ▪ Project State Ledger — [Concept: ...]` + `Memory`, `Protected`, `Active | Threat`) in `plugin/rules/AGENTS.md` and standalone `uvx homunculus-mcp` `initialize.instructions` while keeping Homunculus 100% sidecar-agnostic.
  - Added non-destructive `~/.claude/rules/homunculus.md` auto-export for Claude Code (with `homunculus_v2.md` fallback and dual-user-file preservation), manifest-aware `--uninstall --target` cleanup, and `[NEXT]` `--workspace` reminders for Cursor and Generic installs.
- **Memory & Core/Pack Skill Guardrails (`homunculus/memory/recall.py`, `skills/core/*`, `skills/packs/*`)**:
  - Added first-class `ledger_memory_line` to `recall()`, `preflight()`, and `kickstart()` with defensive handoff source lookup.
  - Restored dropped core-skill guardrails (`claim-verification`, `engineering-sandbox`, `project-memory`) plus vendor-agnostic local sidecar slots (`pre-commit-gate`, `subagent-orchestrator`) and fixed optional pack `SKILL.md` commands (`author-voice-cadence`, `hardware-cad-inspector`).
  - Bumped `pyproject.toml` build-system requirement to `setuptools>=77.0.0` (PEP 639 string `license = "Apache-2.0"` compatibility) and expanded the offline unit suite to `65` tests across `9` suites.

---

## `r1.1.0` — `2026-12-06` *(Public Beta — Aligned With Apprentice `r1.1.0`)*

| Upgrade Impact | Value |
| :--- | :--- |
| **Plugin Re-Sync Required** | **Yes** (`python3 -B scripts/install.py --sync-installed` adds the `session-handoff` core skill, updates MCP/CLI handoff & verify engines, and refreshes `.homunculus-manifest.json`) |
| **Memory Migration Required** | **No** for existing v2 Markdown vaults (`Handoffs/<Project>/` is created automatically on first handoff; existing inline `SESSION-HANDOFF` blocks remain backward-compatible) |
| **Embedding Re-Index Required** | **Automatic** (disposable `.cache/memory_fts.db` refreshes incrementally on next recall—`Handoffs/` and hub `SESSION-HANDOFF` blocks are excluded from FTS5 recall) |
| **Breaking Changes** | **None** for v2 vaults |
| **Migration Notes** | Existing `<memory_root>/` Markdown vaults, `.homunculus.json`, `homunculus_safety.json`, and sibling plugins (e.g., Apprentice `r1.1.0`) remain untouched. |

### Added
- **Dedicated `session-handoff` & `/problem-solve` Core Skills (`8` Core Workflows total: `skills/core/session-handoff/SKILL.md`, `skills/core/problem-solve/SKILL.md`)**:
  - **Dated, Git-Tracked Handoffs (`<memory_root>/Handoffs/<Project>/YYYY-MM-DD_HHMM_<slug>.md`)**: Stores rich, verbatim Markdown handoffs excluded from FTS5/Nomic recall (zero search pollution) while traveling automatically with core memory backups.
  - **Two-Phase Turn-1 Kickstart & Targeted Restart Q&A**: Phase A deep read-only hydration (path-bounded `Deep Context` shortlist, active `Tasks/`, complete `pinned_index` manifest with zero silent invariant drops, and `interim_changes` reconciliation across Git drift, dirty WIP, archived/missing embedded anchors, and new post-handoff lessons) followed by Phase B Kickstart Alignment Brief + Targeted Restart Q&A gate (with clean-directive fast-path and untrusted handoff/quarantine/commit-message guards).
  - **Dated Forking & `body_file` Ingestion**: Added `list_handoffs` MCP/CLI action, `kickstart(handoff_file=...)` for rewinding/forking from earlier checkpoints, and `body_file` MCP ingestion parity with CLI `--body-file`.
- **Verification & Audit Hardening (`homunculus/claims/_engine.py`, `homunculus/mcp_stdio.py`)**:
  - Added `>4 KB` MCP audit spill-bundle protection for large finding payloads.
  - Hardened `homunculus_verify` with PEP 515 numeric underscore support and warning-synonym verification fixes.

### Hardened & Fixed *(Since `r1.0.1`)*
- **Cross-OS, Windows & Python 3.10–3.13 Reliability**: Fixed Windows MCP anonymous-pipe deadlocks, workspace-less CoreGuard CWD handling, symlinked-parent resolution, UTF-8 stdio framing, isolated `repo_docs` subprocess execution, stale/unlinked CWD resilience, and thread-safe `verify_target` / `boundary.py` locking.
- **Core Memory & Handoff Safety (`homunculus/memory/store.py`, `recall.py`, `tree.py`, `hygiene.py`)**:
  - Replaced `re.sub` marker replacement with literal slicing to eliminate Windows backslash and regex backreference crashes (`\U`, `\1`, `\g<0>`, `\d+`) and code-fence marker collisions.
  - Fixed `new_memories_since_handoff` to sort active-project lessons ahead of shared `Host_Runtime/` & `Principles/` entries.
  - Fixed pre-existing `Archive/` lesson-ID collision and status-lookup ordering so `_next_lesson_id()` never reuses archived IDs and `set_lesson_status()` updates live ledgers ahead of `Archive/`.
  - Extended `audit_vault()` cross-entity link scanning to `<memory_root>/Handoffs/`.
- **Offline Verification Suite**: Expanded to `65` unit tests across all `9` test suites (`Phase 1–7`, `Wave 22`, and `test_problem_solve.py`) plus live-vault `bwrap+cow` sandbox verification (`Live Host Mutations: 0`).

---

## `r1.0.1` — `2026-12-04` *(Public Beta — Aligned With Apprentice `r1.0.1`)*

| Upgrade Impact | Value |
| :--- | :--- |
| **Plugin Re-Sync Required** | **Yes** (`python3 -B scripts/install.py --sync-installed` updates installed runtime, CoreGuard hooks, and `.homunculus-manifest.json` provenance) |
| **Memory Migration Required** | **No** for existing v2 Markdown vaults (`Yes` via `homunculus memory migrate` only if upgrading from legacy `v0.3.x` Ring-0 vaults) |
| **Embedding Re-Index Required** | **Automatic** (disposable `.cache/memory_fts.db` refreshes incrementally on next recall—zero manual steps) |
| **Breaking Changes** | **None** for v2 vaults; legacy `v0.3.x` Ring-0 read-only memory locks are retired in favor of Engine-vs-Data separation |
| **Migration Notes** | Existing `<memory_root>/` Markdown vaults, `.homunculus.json`, `homunculus_safety.json`, and sibling plugins (e.g., Apprentice) remain untouched. |

### Added
- **Aligned Release Versioning (`r1.0.1`)**: Unified public release numbering with sibling framework **[Apprentice](https://github.com/Alchemical-3D/Apprentice)** (`Release r1.0.1`) while keeping both tools `100%` standalone and namespace-isolated.
- **4-Wave Compaction-Safe Update System (`HOMUNCULUS_UPDATE.md`, `CHANGELOG.md`, `scripts/install.py`, `install.ps1`)**:
  - Added read-only `--inspect` JSON inventory (`-Inspect` in PowerShell) reporting `repo_version`, `install_method`, `git_sha`, `worktree_dirty`, and all wired clients with their active `--packs`.
  - Added multi-client `--sync-installed` (`-SyncInstalled` in PowerShell) with `--dry-run` preview, preserving each client's recorded `--packs`, `dev_mode`, and Python path.
  - Enriched `.homunculus-manifest.json` with `python_bin` and `git_sha` provenance fields.
  - Upgraded `install.ps1` with automatic real-Python detection (skipping Microsoft Store `WindowsApps` stubs).
- **Visual Documentation Storefront & Layman Guides (`README.md`, `ARCHITECTURE.md`, `docs/`)**:
  - Added 5 custom Alchemical-3D dark-slate SVG diagrams in `docs/images/` covering Engine-vs-Data architecture, Pure FTS5 vs. `0 VRAM` CPU Nomic Embed v1.5 hybrid search, the `kickstart` -> `preflight` -> `handoff` continuity loop, the Obsidian neural knowledge graph, and day-to-day workflows & skill packs.
  - Added `docs/Quick_Start_and_Setup_Guide.md`, `docs/Memory_and_Obsidian_Guide.md`, `docs/Workflows_and_Skill_Packs_Guide.md`, and `docs/FAQ.md`.

### Core Engine Highlights
- **Engine-vs-Data Separation (`CoreGuard` `0444`)**: Installed runtime locks read-only and is guarded by `PreToolUse` `homunculus hook` (once-per-conversation banner dedup, Windows-safe hook exec, chained-command bypass firewall), while your Git checkout and `<memory_root>/` remain `100%` writable.
- **Dynamic Markdown Memory + Optional `0 VRAM` CPU Nomic Hybrid RRF (`homunculus/memory/`)**:
  - Automatic SQLite FTS5 BM25 indexing (`.cache/memory_fts.db`, `< 10 ms` warm recall, `< 5 ms` incremental re-index) with `3`-state gravity (`pinned`, `active`, `archived`) and strict SQL `entity:` isolation.
  - Hardened optional local `/v1/embeddings` client supporting `nomic-embed-text-v1.5` asymmetric prefixes (`search_query:` / `search_document:`), adaptive cosine floor (`median + 0.35 * spread`), Reciprocal Rank Fusion (RRF), NaN/corrupt-blob guards, and query-first fail-fast fallback to pure FTS5.
- **4-Tool MCP Server With 1-to-1 CLI Parity (`homunculus/mcp_stdio.py`)**: `homunculus_memory`, `homunculus_verify` (`VRF-<12hex>` receipts), `homunculus_audit` (multi-encoding secret/compartment boundary + zero-pip portability), and `homunculus_sandbox` (cross-OS Copy-on-Write `bwrap` / APFS / isolated copy).
- **Modular Skill Packs (`--packs`)**: Always-on `core` (`6` skills) plus opt-in `studio`, `hardware`, `learning`, and `voice` packs.

---

## `v0.3.8` — `Legacy Ring-0 Line (Superseded)`

- Legacy symlink-based Antigravity/Claude rules with Ring-0 read-only `0444` locks on memory archives and static `governance_seal.json`.
- Fully migratable non-destructively to `r1.x` via **Path B** in [`HOMUNCULUS_UPDATE.md`](HOMUNCULUS_UPDATE.md#path-b--upgrading-from-legacy-homunculus-v03x-ring-0-to-r1x).
