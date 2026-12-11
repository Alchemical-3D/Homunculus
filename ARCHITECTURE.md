# Homunculus Release `r1.1.2` — Architecture, Engine-vs-Data & Module Map

## 1. Governing Priority Law & Core Pillars

Homunculus `r1.1.2` (`__version__ = "1.1.2"`) is a standalone, pure-Python `3.10+` stdlib AI co-engineering framework governed by one strict hierarchy:

> **`1. Accuracy & Truth > 2. Efficiency > 3. Data Safety > 4. Speed`**

| Governing Pillar | Architectural Contract in Homunculus `r1.1.2` |
| :--- | :--- |
| **Engine vs. Data Separation** | Installed runtime files under `~/.gemini/config/plugins/homunculus` *(or client equivalent)* lock read-only (`0444`) and are guarded by `PreToolUse` CoreGuard (`homunculus hook`). Your Git checkout and `<memory_root>/` stay **100% writable** at all times—zero `0444` locks on memory notes, zero sudo ceremonies. |
| **Dynamic Markdown + FTS5 (+ Opt-In Nomic RRF)** | Every project hub, invariant table, lesson, playbook, and standard is plain human-editable Markdown (Headless or Obsidian Vault mode). A disposable `.cache/memory_fts.db` SQLite FTS5 cache indexes changed files automatically (`< 5 ms` incremental sync, `< 10 ms` warm recall), with opt-in local `/v1/embeddings` RRF hybrid search (`nomic-embed-text-v1.5` asymmetric prefixes, adaptive cosine floor, query-first offline fail-fast). |
| **3-State Gravity & SQL Entity Isolation** | Memories live in three states: `pinned` (`1.5x` weight, always surfaced for active project/scope), `active` (`1.0x`, ranked by BM25 + optional RRF + archetype gravity `TRAP 1.25x > DEAD-END 1.15x > TRADE-OFF 1.05x > WIN 1.00x > NOTE 0.95x`), and `archived` (`0.0x` default recall weight, `0.85x` if explicitly queried with `include_archived=True`). SQL queries strictly isolate by `entity:` plus the `shared` cleanroom shelf (`Principles/`, `Host_Runtime/`, `Profile/`). |
| **4-Tool MCP = 1:1 CLI Parity** | `homunculus/mcp_stdio.py` exposes 4 orthogonal tools (`homunculus_memory`, `homunculus_verify`, `homunculus_audit`, `homunculus_sandbox`) over pure-stdlib JSON-RPC 2.0 stdio, mirroring `python3 -B -m homunculus <memory|verify|audit|sandbox>` 1:1. |
| **Closed-World Deterministic Verification** | `homunculus_verify` indexes primary workspace sources (Markdown tables, `.cfg`, `.json`, live `git rev-parse` SHAs, 24-byte PNG `IHDR` dimensions) and checks quantitative claims, `[CALC]` math, and `#L` line anchors without relying on LLM judgment—issuing `VRF-<12hex>` receipts and enforcing `[TBD: ...]` for missing data. |
| **Standalone Namespace Isolation** | Ships a lean `3,364 B` always-on rule (`plugin/rules/AGENTS.md`, auto-injected by Antigravity + exported to `~/.claude/rules/homunculus.md` on Claude Code and `.cursor/rules/homunculus.mdc` on Cursor), `8` Core skills (including `session-handoff` and `problem-solve`), isolated `homunculus-guard` hook key, and `homunculus` MCP server key—zero coupling to any sibling plugin (such as Apprentice). |

---

## 2. Three-Layer Storage & Mutability Map

| Layer | Location | Mutability | Protection / Indexing |
| :--- | :--- | :--- | :--- |
| **Source Repository** | `<repo_root>/` | `100%` Writable | Standard Git checkout (`homunculus/`, `skills/`, `plugin/`, `scripts/install.py`, `tests/`). |
| **Installed Runtime** | `~/.gemini/config/plugins/homunculus` *(client-specific)* | Read-Only (`0444`) | `PreToolUse` CoreGuard blocks ad-hoc edits, symlink/env-var/newline-chain bypasses, and unverified scripts; upgrades run exclusively via single, unchained `scripts/install.py` invocations. |
| **Dynamic Memory** | `<memory_root>/` | `100%` Writable | Git-backed Markdown (Headless or Obsidian) + disposable `.cache/memory_fts.db` FTS5 cache + opt-in local vector cache (`chunks_vec`). |

---

## 3. MCP Tools & 1:1 CLI Surface

| MCP Tool | CLI Equivalent | Actions / Modes |
| :--- | :--- | :--- |
| **`homunculus_memory`** | `python3 -B -m homunculus memory ...` | `kickstart`, `preflight`, `recall`, `add`, `set_status`, `handoff`, `list_handoffs`, `sync_tree`, `audit`, `promote_principle`, `migrate`, `init`, `init_project` |
| **`homunculus_verify`** | `python3 -B -m homunculus verify ...` | Deterministic quantitative, dimensional `[CALC]`, and `#L` citation verifier (`VRF-<12hex>` receipt) |
| **`homunculus_audit`** | `python3 -B -m homunculus audit ...` | `boundary_staged`, `boundary_worktree`, `boundary_paths`, `portability`, `memory_hygiene`, `repo_docs` |
| **`homunculus_sandbox`** | `python3 -B -m homunculus sandbox ...` | Cross-OS Copy-on-Write (`bwrap` hardened namespaces -> macOS APFS clone -> isolated `copytree` + host SHA-256 verification) |

---

## 4. Python Package & Module Map (`Pure Python 3.10+ Stdlib`)

| Surface / Module | Responsibility | Dependency Policy |
| :--- | :--- | :--- |
| `plugin/rules/AGENTS.md` | Always-on co-engineering rigor, accuracy, data safety, memory boundary & mandatory compact Project State Ledger rule (`3,364 B`) | Lean prompt surface |
| `homunculus/__init__.py`, `__main__.py` | Package version (`1.1.2` / `r1.1.2`) & unified CLI (`status`, `memory`, `verify`, `audit`, `sandbox`, `hook`, `mcp`) | Pure stdlib |
| `homunculus/config.py` | Workspace `.homunculus.json` discovery, manifest loader, pack registry (`VALID_PACKS`, `PACK_SKILLS`) | Pure stdlib |
| `homunculus/hook.py` | Portable Antigravity + Claude Code `SessionStart`/`PreInvocation` once-per-conversation banner & `PreToolUse` CoreGuard firewall | Pure stdlib |
| `homunculus/mcp_stdio.py` | Pure-stdlib JSON-RPC 2.0 stdio MCP server exposing the 4 core tools | Pure stdlib |
| `homunculus/memory/store.py` | Writable Markdown vault CRUD, 3-state gravity (`pinned`/`active`/`archived`), dated `Handoffs/<Project>/` writer & anchor extractor | Pure stdlib |
| `homunculus/memory/fts_index.py` | Disposable SQLite FTS5 indexer (`.cache/memory_fts.db`, Porter+Unicode61, BM25 column weights `2.5, 1.5, 2.0, 1.0`, `chunks_vec` table) | Pure stdlib (`sqlite3`) |
| `homunculus/memory/recall.py` | Entity-isolated `kickstart` (dated handoffs, forking, interim drift & full `pinned_index`), `preflight`, and gravity-weighted `recall` | Pure stdlib |
| `homunculus/memory/embeddings.py` | Opt-in local `/v1/embeddings` client, Nomic asymmetric prefixes, adaptive cosine floor, RRF merge, offline fail-fast | Pure stdlib (`urllib`) |
| `homunculus/memory/hygiene.py`, `tree.py`, `migrate.py` | Non-blocking vault audit, `promote_principle`, `AUTO-TREE` generator, and non-destructive `v0.3.x` -> `r1.x` migration | Pure stdlib |
| `homunculus/claims/verify.py`, `_engine.py` | Closed-world quantitative/`[CALC]`/`#L` verifier (`27` qualifier groups, `VRF-<12hex>` receipts, pure-JSON `SourceIndex` cache) | Pure stdlib |
| `homunculus/safety/boundary.py`, `_boundary_engine.py` | Live staged/worktree/push secret & compartment scanner (`UTF-8/16/32`, `.xlsx`/`.docx`/`.3mf` ZIP XML, BiDi/Tag checks) | Pure stdlib |
| `homunculus/safety/portability.py`, `_portability_engine.py` | AST zero-pip & zero-PII portability auditor | Pure stdlib (`ast`) |
| `homunculus/sandbox/runner.py`, `_runner_engine.py` | Cross-OS Copy-on-Write (`bwrap`/APFS/`copytree`) dry-run bench with `EROFS` fallback & `VALIDATOR_CRASH` fail-closed guards | Pure stdlib |
| `homunculus/packs/__init__.py` | Lazy resolver for optional pack scripts (`studio`, `hardware`, `learning`, `voice`) | Pure stdlib (lazy optional `PIL`) |
| `scripts/install.py`, `install.sh`, `install.ps1` | Cross-OS atomic installer (`--inspect`, `--sync-installed`, `--client`, `--packs`, `--upgrade`, `--uninstall`, `--dry-run`, `--clean-legacy-symlinks`) | Pure stdlib |
