# Homunculus `r2.1.2` — Architecture & Module Map

**Pure Python `3.10+` Stdlib · Acyclic Layered DAG (Layers 0–3) · Zero External Telemetry**

---

## 1. Governing Priority Law

`1. Accuracy & Truth > 2. Data Safety > 3. Efficiency > 4. Speed`

Homunculus enforces deterministic local verification (`VRF-<12hex>`), Copy-on-Write sandboxing (`bwrap+cow`), multi-compartment secret/entity auditing, and Obsidian-native v2 Markdown memory with zero third-party pip dependencies and zero outbound phone-home calls.

---

## 2. Three-Layer Storage & Mutability Map

| Layer | Location | Mutability | Purpose |
| :--- | :--- | :--- | :--- |
| **1. Core Runtime** | Installed client dir (e.g. `~/.pi/agent/homunculus`) | **Read-only (`0444`, CoreGuard)** | Python engine, Pi extension (`clients/pi/`), rules (`AGENTS.md`), and skill packs. Upgraded only via `scripts/install.py`. |
| **2. User Memory Vault** | `<memory_root>/` (`projects/<p>/_project.md`, `memories/`, `references/`, `handoffs/`) | **100% Writable (Git & Obsidian)** | Plain Markdown engineering state, invariants, atomic lessons, distilled reference sheets, and dated session handoffs. |
| **3. Disposable Cache** | `<memory_root>/.cache/index.db` | **Disposable / Gitignored** | Local packed float32 Nomic vector + SQLite FTS5 index (rebuilt from Markdown via `memory rebuild-index`) plus ephemeral 14-day quarantined staging queue (cleared on index rebuild). |

---

## 3. Acyclic Layered DAG (Layers 0–3) & Module Map

All production modules under `homunculus/` form a strict acyclic dependency graph across Layers 0–3 (`0` import cycles, `0` `sys.modules` hacks, verified by `tests/test_architecture_invariants.py`):

### Layer 0 — Zero-Heavy-Import Leaves
- `homunculus/__init__.py` — Canonical version (`2.1.2`).
- `homunculus/fs_io.py`, `homunculus/text_utils.py`, `homunculus/shell.py`, `homunculus/proc_utils.py`, `homunculus/ast_utils.py` — Pure stdlib primitives.
- `homunculus/config.py`, `homunculus/hook_state.py`, `homunculus/mcp_schemas.py` — Config, read-only-safe hook state, and MCP tool JSON schemas.

### Layer 1 — Domain Packages
- **`homunculus/claims/`** (`constants`, `provenance`, `index`, `calc`, `transcript`, `auditor`, `registry`, `verify`) — Deterministic claim verifier, `[CALC]` evaluator, JSON key-suffix matcher, and `VRF-<12hex>` receipt engine.
- **`homunculus/safety/`** (`policy`, `decoder`, `scanner`, `git_adapter`, `boundary`, `portability`, `__main__`) — Secret/PII/Office/UTF-16 scanner, entity/compartment firewall, portability auditor, and `python3 -m homunculus.safety` pre-push CLI.
- **`homunculus/sandbox/`** (`cow`, `transcript`, `ab_eval`, `cli_runner`, `runner`) — `bwrap+cow` / APFS / isolated-copy dry-run executor with `0` live host mutations.
- **`homunculus/memory/`** (`store`, `index`, `recall`, `embeddings`, `distill`, `staging`, `handoffs`) — Obsidian-native v2 vault store, SQLite FTS5 + optional local embeddings endpoint RRF hybrid search, surprisal-gated curation, approval-gated document distillation (`references/`), quarantined TTL staging harvesters, and git-drift handoffs.

### Layer 2 — Orchestration & Pack Runtime
- **`homunculus/packs/`** — Skill pack script registry (`audit_repo_docs.py`, `render_diagram.py`, `format_image.py`, `inspect_hardware_ecosystem.py`).
- **`homunculus/mcp_stdio.py`** — Lazy-importing `stdio` JSON-RPC MCP server (`homunculus_verify`, `homunculus_audit`, `homunculus_sandbox`, plus `homunculus_memory` when `memory` pack is enabled).

### Layer 3 — Entrypoints & Client Integration
- **`homunculus/hook_fastpath.py` & `homunculus/hook.py`** — Zero-heavy-import lifecycle guard.
- **`homunculus/__main__.py`** — Terminal CLI (`version`, `status`, `hook`, `mcp`, `verify`, `audit`, `sandbox`, `memory`).
- **`clients/pi/`** (`index.ts`, `guard.ts`, `memory.ts`, `tools.ts`, `worker.ts`) — Pi-first `r2.1.2` native extension.
- **`scripts/install.py`** (+ `install.sh`, `install.ps1`) — Atomic installer, CoreGuard read-only sealer, `--inspect`, `--upgrade`, and `--sync-installed`.
