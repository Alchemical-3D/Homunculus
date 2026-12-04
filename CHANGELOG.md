# Homunculus Changelog

All notable releases of **Homunculus** are documented here with a structured **Upgrade Impact** summary so end-users and their AI assistants (via [`HOMUNCULUS_UPDATE.md`](HOMUNCULUS_UPDATE.md)) can assess every update deterministically before touching disk.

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
- Fully migratable non-destructively to `r1.0.1` via **Path B** in [`HOMUNCULUS_UPDATE.md`](HOMUNCULUS_UPDATE.md#path-b--upgrading-from-legacy-homunculus-v03x-ring-0-to-r101).
