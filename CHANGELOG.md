# Homunculus Changelog

All notable releases of **Homunculus** are documented here with a structured **Upgrade Impact** summary so end-users and their AI assistants (via [`HOMUNCULUS_UPDATE.md`](HOMUNCULUS_UPDATE.md)) can assess every update deterministically before touching disk.

---

## `r2.2.0` — `2026-12-31` *(Approval-Gated Document Distillation, Quarantined Staging, Full-Body Memory Reads & Core LOC Cleanup)*

| Upgrade Impact | Value |
| :--- | :--- |
| **Plugin Re-Sync Required** | **Yes** (`python3 -B scripts/install.py --sync-installed` updates installed Python runtime, Pi extension `/distill` & compaction anchor, MCP schemas, and `.homunculus-manifest.json` to `2.2.0`) |
| **Memory Migration Required** | **No** (existing `<memory_root>/` Markdown vaults stay compatible, and `.cache/index.db` upgrades to schema v3 automatically) |
| **Embedding Re-Index Required** | **No** (auto-synced on first access, with optional `memory rebuild-index` to refresh vectors cleanly) |
| **Breaking Changes** | **None** for public MCP, CLI, Pi, or vault contracts. Retired unused v1 A/B eval and transcript CLI flags (`--blind-*`, `--visible-*`, `--compare-*`, `--transcript`). All `148` offline unit tests pass. |
| **Migration Notes** | Existing `<memory_root>/` vaults, `.homunculus.json`, and `homunculus_safety.json` remain untouched. Re-sync installed clients to activate `distill`, quarantined TTL staging, untruncated memory reads, and compact MCP schemas. |

### Added & Improved
- **Approval-Gated Document Distillation & Quarantined Staging (`homunculus/memory/distill.py`, `homunculus/memory/staging.py`, `homunculus/memory/index.py`, `clients/pi/memory.ts`)**:
  - Added the 6th `homunculus_memory` action (`distill`, `dry_run=True` default) plus CLI `memory extract` and Pi `/distill` to convert text, Office ZIP (`.docx`/`.pptx`/`.xlsx`), and PDF specs into citation-anchored `REF-<8hex>` reference sheets under `projects/<p>/references/`. Includes deterministic citation/injection linting, section conflict checks against active/pinned `MEM-*` notes, `source_sha256` deduplication, cleanroom path sanitization, and priority-capped mixed recall (`<= 2` hits, `<= 35%` of `char_budget` behind atomic memories).
  - Added quarantined TTL staging (`staged_candidates` in `.cache/index.db`, `14`-day TTL, max `20`/project, secret-dropping, invisible to `recall`) with deterministic zero-LLM harvesters for cold compaction ledgers and `fix:`/`revert:`/`BREAKING` git drift commits, plus CLI `memory staged [--clear]`.
- **Full-Body Memory Reads & Soft Write-Time Size Advisories (`homunculus/memory/handoffs.py`, `homunculus/memory/recall.py`, `homunculus/memory/store.py`, `clients/pi/memory.ts`)**:
  - Removed silent body truncation from `kickstart` (`pinned_invariants` and `latest_handoff`) and Pi compaction anchors.
  - Switched `recall` to whole-note boundary packing (`DEFAULT_CHAR_BUDGET=12000`, `MAX_CHAR_BUDGET=64000`) with explicit `omitted_candidates` reporting and clean reference deferral when atomic memories fill the budget.
  - Added non-blocking write-time `size_advisory` guidance (`1500` chars pinned, `3000` chars active, `4000` chars handoff) on `remember`, `update`, and `handoff`.
- **Data Safety Rule Hardening (`plugin/rules/AGENTS.md`)**:
  - Added an explicit always-on prohibition against downloading, installing, or running uncached external packages, tools, binaries, or extensions (including into `/tmp` via `npm`/`npx`/`pip`/`uvx`/`curl`) without explicit user approval, even in trusted mode.
- **Codebase Cleanup, Deduplication & Compact MCP Schemas (`homunculus/`, `docs/`)**:
  - Removed dead legacy v1 A/B eval and Antigravity transcript modules, unified note/reference SQLite v3 index & memory pipelines, deduplicated claims/hook helpers (`−1,825` net LOC across `homunculus/`), and compacted `homunculus/mcp_schemas.py` descriptions (`994` est. Turn-1 MCP schema tokens across all `4` tools / `6` memory actions / `28` properties).
  - Expanded `docs/Memory_and_Obsidian_Guide.md` with action-by-action usage examples, native Pi slash commands, and a new `docs/images/diagram_memory_reconsolidation.svg` diagram, while syncing `docs/Workflows_and_Skill_Packs_Guide.md` and `docs/Commands_and_Reference_Guide.md`.

---

## `r2.1.2` — `2026-12-27` *(Rule & Skill Hardening, Priority Law Promotion, Sandbox CLI & CoreGuard Parity)*

| Upgrade Impact | Value |
| :--- | :--- |
| **Plugin Re-Sync Required** | **Yes** (`python3 -B scripts/install.py --sync-installed` updates installed rules, skills, Pi `guard.ts`, Python `hook_state.py`, and `.homunculus-manifest.json` to `2.1.2`) |
| **Memory Migration Required** | **No** |
| **Embedding Re-Index Required** | **No** |
| **Breaking Changes** | **None** — backward-compatible CLI, MCP, Pi, and skill-pack contracts; all `128` offline unit tests pass. |
| **Migration Notes** | Existing `<memory_root>/` vaults, `.homunculus.json`, and `homunculus_safety.json` remain untouched. Re-sync installed clients to activate the updated Priority Law, CoreGuard parity, and zero-bytecode skill scripts. |

### Hardened & Fixed
- **Priority Law & Cross-Rule Consistency (`plugin/rules/AGENTS.md`, `homunculus/mcp_schemas.py`, `skills/`, `ARCHITECTURE.md`, `templates/`)**:
  - Promoted `Data Safety` above `Efficiency` across Homunculus core (`1. Accuracy & Truth > 2. Data Safety > 3. Efficiency > 4. Speed`) and synchronized `MCP_SERVER_INSTRUCTIONS` ledger scope with `AGENTS.md` (omit on read-only Q&A/audits).
  - Aligned `claim-verification` and `hardware-cad-inspector` to verify authored/modified Markdown docs only, updated the anti-snoop guard from deleted `homunculus/claims/_engine.py` to `homunculus/claims/` (`auditor.py`, `constants.py`, `calc.py`), replaced orphaned `[SANDBOX-PENDING]` / `FAULT_ESCAPED` / v1 vault file references (`Tasks/<Entity>_Tasks.md`, `<Project>_Software.md`, `Fasteners_and_Inserts.md`, `DEAD-END`), fixed the `doc_templates.md` CAD fastener contradiction, removed Antigravity-only `ask_question`, separated CLI-only `init <vault>` from Pi `/memory`, and clarified `prompt-forge`'s shipped `templates/` library plus optional `<memory_root>/Templates/Prompts/` override.
- **Sandbox CLI, Structured `--spec` Faults & VRF Post-Stamp Integrity (`homunculus/__main__.py`, `homunculus/sandbox/cli_runner.py`, `skills/core/problem-solve/scripts/problem_solve.py`)**:
  - Switched `homunculus sandbox dry-run --cmd` from `nargs="+"` to `nargs=argparse.REMAINDER` with Python 3.14 `--cmd --` normalization so flagged commands (`python3 -B -m unittest`) run cleanly across OSes.
  - Stored structured `--spec` JSON fault entries directly in `cli_runner.py` to prevent `::` / `@@` delimiter collisions on `pytest` node IDs and literals.
  - Refreshed the VRF registry `target_sha256` fail-closed after `problem_solve.py --verify` stamps `vrf_receipt:` in-place (`0 STALE_TARGET` while keeping post-stamp tampering fail-closed).
- **CoreGuard Parity, Simplification & Bytecode Hygiene (`homunculus/hook_state.py`, `clients/pi/guard.ts`, skill scripts, `scripts/check_docs_drift.py`)**:
  - Unified Python `hook_state.py` and Pi `guard.ts` with shared safe-Python preamble parsing, cross-OS quote-aware metacharacter checks (allowing double-quoted `()` / `->` while blocking `$(`, backticks, unclosed quotes, and Windows single-quote chaining), allowlisted `-m homunculus` CLI invocations with harmless-redirect stripping, and `-m`/`-Bm`/`-Bc` bypass protection.
  - Set `sys.dont_write_bytecode = True` across `problem_solve.py`, `render_diagram.py`, `format_image.py`, and `memory_admin.py` alongside `python3 -B` and unified `<installed_root>` placeholders in `SKILL.md`s (`0` `__pycache__` writes in deployed runtimes).
  - Extended `scripts/check_docs_drift.py` to guard `plugin/rules/AGENTS.md` and every `skills/**/*.md` against removed monolith modules, old Priority Law ordering, retired skill tokens, and sibling-plugin isolation violations.

---

## `r2.1.1` — `2026-12-26` *(Cross-Harness & Cross-OS Parity, Installer Hardening, 7-Cell CI & `2.1.1` Manifest Unification)*

| Upgrade Impact | Value |
| :--- | :--- |
| **Plugin Re-Sync Required** | **Yes** (`python3 -B scripts/install.py --sync-installed` updates installed hooks, Pi guard/memory bridge, and `.homunculus-manifest.json` to `2.1.1`) |
| **Memory Migration Required** | **No** |
| **Embedding Re-Index Required** | **No** |
| **Breaking Changes** | **None** — default `--client` / `-Client` is locked to `pi` with supported allowlist `pi`, `antigravity`, `cursor`, `generic`; dropped third-party harness templates were removed. |
| **Migration Notes** | Existing `<memory_root>/` vaults, `.homunculus.json`, and `homunculus_safety.json` remain untouched. Users invoking `templates/hooks/post-worktree-sync.sh` should refresh their hook copy for the v2 `homunculus.memory.store` + `sync_fts` layout. |

### Added & Hardened
- **Cross-Harness Hook & CoreGuard Parity (`homunculus/hook_state.py`, `homunculus/hook_fastpath.py`, `homunculus/hook.py`, `plugin/hooks.json.template`, `clients/pi/`)**:
  - Enabled case-insensitive hook event dispatch (`preToolUse`, `sessionStart`, `preInvocation` alongside PascalCase) and added Cursor/Windows/Generic file-mutating and shell tool matchers (`StrReplace`, `Delete`, `delete_file`, `search_replace`, `Shell`, `run_terminal_cmd`, `PowerShell`, `pwsh`) plus `cmd` payload fallback.
  - Hardened `clients/pi/guard.ts` with `pwsh` coverage, case-insensitive tool-name checks, `input.cmd` fallback, and Windows `py -3`/`.exe` blessed-installer recognition; replaced hardcoded `python3` in `clients/pi/memory.ts` `/memory onboard` with `worker.config.pythonBin`.
- **Installer & Cross-OS Safety (`scripts/install.py`, `install.ps1`, `templates/hooks/post-worktree-sync.sh`, `homunculus/memory/store.py`)**:
  - Defaulted `--client` / `-Client` to `pi` across `scripts/install.py` and `install.ps1`, locked the supported harness allowlist (`pi`, `antigravity`, `cursor`, `generic`), and removed dropped third-party harness adapters/templates.
  - Hardened `scripts/install.py` diff-aware skip-gate to compare `memory_root` on non-Pi clients, warn on unbound `memory` packs, display `memory_root` in install summaries, and block symlinked ancestor components.
  - Added `-MemoryRoot` to `install.ps1`, switched script resolution to nested cross-platform `Join-Path`, and made the Microsoft Store Python stub filter slash-agnostic.
  - Migrated `templates/hooks/post-worktree-sync.sh` to v2 `homunculus.memory.store` + `sync_fts`, added case-insensitive project collision guards in `init_project`, and added legacy v1 `memory_dir` diagnostic hints in `resolve_memory_root`.
- **7-Cell Cross-OS CI, Release Parity & Verification (`.github/workflows/ci.yml`, `scripts/check_docs_drift.py`)**:
  - Re-enabled `push` (`main`) and `pull_request` (`main`) CI triggers alongside `workflow_dispatch`, added `cursor` and `generic` installer dry-runs across both POSIX and Windows PowerShell matrix cells, and wired `scripts/check_docs_drift.py` into CI.
  - Unified `2.1.1` across `homunculus/__init__.py`, `plugin/plugin.json`, `pyproject.toml`, and `server.json`, live-verified Pi and Antigravity harnesses on Linux, refreshed published docs and SVG numeric labels, and expanded the offline unit suite to `128` passing tests.

---

## `r2.1.0` — `2026-12-25` *(Core `prompt-forge` Interactive Prompt Launchpad, Memory `Templates/` Support & `v2` Diagram Parity)*

| Upgrade Impact | Value |
| :--- | :--- |
| **Plugin Re-Sync Required** | **Yes** (`python3 -B scripts/install.py --sync-installed` installs `skills/core/prompt-forge/` and updates `.homunculus-manifest.json`) |
| **Memory Migration Required** | **No** |
| **Embedding Re-Index Required** | **No** |
| **Breaking Changes** | **None** — additive core skill (`6` Core skills + `3` optional packs) and non-breaking memory vault `Templates/` & `global/` subfolder support. |
| **Migration Notes** | Existing `<memory_root>/` vaults, `.homunculus.json`, and `homunculus_safety.json` remain untouched. Optionally add custom prompt templates under `<memory_root>/Templates/Prompts/` to override or extend shipped `prompt-forge` templates. |

### Added & Hardened
- **Interactive Prompt Authoring Core Skill (`skills/core/prompt-forge/`)**:
  - Shipped lean, portable core skill (`SKILL.md` + `8` lazy-loaded templates under `templates/base/` and `templates/domains/`) registered in `PACK_SKILLS["core"]`.
  - Supports **Monolithic Mode** (short/mid-horizon) and **4-file Prompt-Kit Mode** (`SPEC.md`, `RUNBOOK.md`, `STATE_LEDGER.md`, `VERIFY_RUBRIC.md`) with a **Phase 0 Mode Gate**, conditional context-driven **Round-2** follow-ups, **Monolithic scope-vs-mode escalation**, clean-milestone context compression nudges, suggestive/context-driven refinement loops, and `6` composable engineering/maker domain overlays (`coding`, `hardware_cad`, `firmware`, `documentation`, `research`, `ai_dev`).
  - Kept `prompt_kit.md` under `4 KB` (`3,836 B`) with zero bare placeholders so harnesses read templates verbatim in a single pass.
- **Memory Vault `Templates/` & `global/` Subfolder Support (`homunculus/memory/`)**:
  - Exempted `<memory_root>/Templates/` from strict lesson-frontmatter audit checks and added 1-level `global/` subfolder indexing (`afdc298`).
- **Documentation, VRF & `v2` Diagram Parity (`README.md`, `docs/`, `docs/images/*.svg`)**:
  - Refreshed all `6` published SVG diagrams to match the `v2` `6`-Core + `3`-Pack architecture, updated `Commands_and_Reference_Guide.md` and `Workflows_and_Skill_Packs_Guide.md` for `/prompt-forge`, re-verified stale VRF receipts, and confirmed `125` passing offline unit tests.

---

## `r2.0.0` — `2026-12-23` *(Pi-First `v2` Architecture, Obsidian-Native v2 Memory & Documentation Rebuild)*

| Upgrade Impact | Value |
| :--- | :--- |
| **Plugin Re-Sync Required** | **Yes** (`python3 -B scripts/install.py --client pi --packs core,memory,studio,hardware --memory-root <path> --upgrade`) |
| **Memory Migration Required** | **v2 Vault Layout** (`projects/<p>/_project.md`, `memories/`, `handoffs/`; run `python3 -B -m homunculus memory rebuild-index`) |
| **Embedding Re-Index Required** | **Optional** (run `memory rebuild-index` if using local CPU Nomic `/v1/embeddings`) |
| **Breaking Changes** | **Pi-First `v2` Surface** — streamlined `5` Core skills + `3` optional packs (`memory`, `studio`, `hardware`), `5`-action `homunculus_memory` (`kickstart`/`recall`/`remember`/`update`/`handoff`), and removal of legacy `_boundary_engine.py` shim in favor of `python3 -B -m homunculus.safety`. |
| **Migration Notes** | Existing `<memory_root>/` Markdown vaults, `.homunculus.json`, `homunculus_safety.json`, and other installed plugins remain untouched. Users who copied `templates/hooks/pre-push.sh` must refresh their hook to invoke `python3 -B -m homunculus.safety --repo "$REPO_ROOT" --push-stdin`. |

### Added & Hardened
- **Pi-First Native Extension (`clients/pi/`)**: Shipped lean TypeScript extension (`index.ts`, `guard.ts`, `memory.ts`, `tools.ts`, `worker.ts`) with CoreGuard read-only runtime protection (`0444`), zero external telemetry, and strict standalone namespace isolation.
- **Obsidian-Native v2 Memory Vault (`homunculus/memory/`)**: Standardized `projects/<p>/_project.md`, `memories/`, and `handoffs/` with SQLite FTS5 + optional `0 VRAM` CPU Nomic hybrid recall, surprisal-gated curation, `unpinned_active_count` Turn-1 short-circuiting, git-drift handoffs, and `memory rebuild-index` CLI.
- **Structured JSON Claim Verification (`homunculus/claims/`)**: Added JSON key-suffix metric verification alongside `[CALC]` math, `#L` source citations, and cryptographic `VRF-<12hex>` receipts.
- **Front-Page & Documentation Rebuild**: Rebuilt `README.md` (`<= 8 KB`), regenerated `docs/images/homunculus_hero_card.svg` for `r2.0.0`, retired duplicate `HOMUNCULUS_START_HERE.md`, streamlined `docs/`, `HOMUNCULUS_UPDATE.md`, and `ARCHITECTURE.md`, and verified `124` unit tests in `bwrap+cow` isolation.
- **Acyclic 4-Layer Architectural Rework & Pre-Push Red-Team Hardening (`homunculus/`, `scripts/`, `tests/`)**:
  - Enforced strict acyclic 4-layer DAG (`0` cycles, `0` `sys.modules` hacks) with zero-heavy-import `hook_fastpath.py`, lazy `mcp_stdio.py`, and `14` closed pre-push adversarial vectors (`RT-01`–`RT-14`).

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
| **Migration Notes** | Re-sync removes legacy `rules/homunculus.md` inside the installed plugin directory and replaces it with `rules/AGENTS.md` (`3,400 B`, read-only `0444`). Existing `<memory_root>/` vaults and other installed plugins remain untouched. |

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

## `r1.1.0` — `2026-12-06` *(Public Beta — Release `r1.1.0`)*

| Upgrade Impact | Value |
| :--- | :--- |
| **Plugin Re-Sync Required** | **Yes** (`python3 -B scripts/install.py --sync-installed` adds the `session-handoff` core skill, updates MCP/CLI handoff & verify engines, and refreshes `.homunculus-manifest.json`) |
| **Memory Migration Required** | **No** for existing v2 Markdown vaults (`Handoffs/<Project>/` is created automatically on first handoff; existing inline `SESSION-HANDOFF` blocks remain backward-compatible) |
| **Embedding Re-Index Required** | **Automatic** (disposable `.cache/memory_fts.db` refreshes incrementally on next recall—`Handoffs/` and hub `SESSION-HANDOFF` blocks are excluded from FTS5 recall) |
| **Breaking Changes** | **None** for v2 vaults |
| **Migration Notes** | Existing `<memory_root>/` Markdown vaults, `.homunculus.json`, `homunculus_safety.json`, and other installed plugins remain untouched. |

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

## `r1.0.1` — `2026-12-04` *(Public Beta — Release `r1.0.1`)*

| Upgrade Impact | Value |
| :--- | :--- |
| **Plugin Re-Sync Required** | **Yes** (`python3 -B scripts/install.py --sync-installed` updates installed runtime, CoreGuard hooks, and `.homunculus-manifest.json` provenance) |
| **Memory Migration Required** | **No** for existing v2 Markdown vaults (`Yes` via `homunculus memory migrate` only if upgrading from legacy `v0.3.x` Ring-0 vaults) |
| **Embedding Re-Index Required** | **Automatic** (disposable `.cache/memory_fts.db` refreshes incrementally on next recall—zero manual steps) |
| **Breaking Changes** | **None** for v2 vaults; legacy `v0.3.x` Ring-0 read-only memory locks are retired in favor of Engine-vs-Data separation |
| **Migration Notes** | Existing `<memory_root>/` Markdown vaults, `.homunculus.json`, `homunculus_safety.json`, and other installed plugins remain untouched. |

### Added
- **Unified Release Versioning (`r1.0.1`)**: Standardized public release numbering (`Release r1.0.1`) with `100%` standalone namespace isolation.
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
