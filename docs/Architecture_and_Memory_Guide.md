# Homunculus v2 — Architecture, Dynamic Memory & CLI Reference

Homunculus v2 (`Apache-2.0`, pure Python `3.10+` standard library) separates **Immutable Installed Tooling** from **Writable User Engineering Memory** under one governing priority hierarchy:

> **`1. Accuracy & Truth > 2. Efficiency > 3. Data Safety > 4. Speed`**

---

## 1. Engine vs. Data Architecture

| Layer | Location | Mutability | Protection / Indexing |
| :--- | :--- | :--- | :--- |
| **Source Repository** | `<repo_root>/` | 100% Writable | Standard Git checkout (`homunculus/`, `skills/`, `plugin/`, `scripts/install.py`, `tests/`) |
| **Installed Runtime** | `~/.gemini/config/plugins/homunculus` *(client-specific)* | Read-Only (`0444`) | `PreToolUse` CoreGuard (`homunculus hook`) blocks ad-hoc edits; upgrades run exclusively via single unchained `scripts/install.py` invocations |
| **Dynamic Memory** | `<memory_root>/` | 100% Writable | Git-backed Markdown (Headless or Obsidian) + disposable SQLite FTS5 cache (`.cache/memory_fts.db`) + opt-in local embeddings |

---

## 2. MCP Tools & 1-to-1 CLI Parity

Every MCP tool maps 1-to-1 to `python3 -B -m homunculus ...`:

| MCP Tool | CLI Equivalent | Actions / Modes |
| :--- | :--- | :--- |
| **`homunculus_memory`** | `python3 -B -m homunculus memory ...` | `kickstart`, `preflight`, `recall`, `add`, `set_status`, `handoff`, `sync_tree`, `audit`, `promote_principle`, `migrate`, `init`, `init_project` |
| **`homunculus_verify`** | `python3 -B -m homunculus verify ...` | Deterministic quantitative, dimensional `[CALC]`, and `#L` citation verifier (`VRF-<12hex>`) |
| **`homunculus_audit`** | `python3 -B -m homunculus audit ...` | `boundary_staged`, `boundary_worktree`, `boundary_paths`, `portability`, `memory_hygiene`, `repo_docs` |
| **`homunculus_sandbox`** | `python3 -B -m homunculus sandbox ...` | Cross-OS Copy-on-Write (`bwrap` / APFS / isolated copy) validation bench |

---

## 3. Dynamic Markdown Memory (3-State Gravity)

- **`pinned`**: Always surfaced for the active project or global profile (`Profile/Decision_Profile.md`, subsystem invariants).
- **`active`**: Ranked dynamically via SQLite FTS5 (+ optional local `/v1/embeddings` RRF reranking).
- **`archived`**: Excluded from default recall while remaining 100% writable/removable in Obsidian or Git.
- **Entity Isolation**: Each project hub (`Projects/<Project>/<Project>.md`) declares `entity:` and `compartment:`. Recall isolates strictly to the active entity plus the `shared` shelf (`Principles/`, `Host_Runtime/`, `Profile/`).
- **Zero Lock Ceremony**: Edit, reorganize, or delete stale notes directly in Obsidian or any editor; `.cache/memory_fts.db` re-indexes automatically on the next `homunculus_memory` call.
