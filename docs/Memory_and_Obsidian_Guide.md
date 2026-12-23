# 🧠 Homunculus Memory & Obsidian Vault Guide (`r2.0.0`)

**Obsidian-Native v2 Markdown Vault, SQLite FTS5 + Optional CPU Nomic Hybrid Recall & Git-Drift Session Handoffs**

---

## 1. v2 Vault Layout (Plain Markdown You Own)

Homunculus stores all project memory in a writable, Git-friendly Markdown directory (`<memory_root>/`). Opening it in [Obsidian](https://obsidian.md) gives you a live `[[wikilink]]` knowledge graph with zero vendor lock-in:

```text
<memory_root>/
├── projects/
│   └── <project>/
│       ├── _project.md          # Pinned invariants, goals, constraints & entity tag
│       ├── memories/            # Atomic engineering lessons & decisions (YAML frontmatter)
│       └── handoffs/            # Dated session handoff briefs (git HEAD + open work)
└── .cache/
    └── memory_fts.db            # Disposable local SQLite FTS5 + embedding cache (gitignore this)
```

- **Writable by you, never locked by CoreGuard:** Edit notes directly in Obsidian or any text editor.
- **Disposable cache:** `.cache/memory_fts.db` is rebuilt automatically from Markdown at any time via `python3 -B -m homunculus memory rebuild-index`. Never commit `.cache/` to Git.
- **Entity & compartment isolation:** Frontmatter `entity:` and `compartment:` (`private`, `public`, `cleanroom`) prevent cross-client memory bleed.

---

## 2. The 5 Memory Actions (`homunculus_memory`)

When the `memory` pack is installed (`--packs core,memory`), Homunculus exposes `homunculus_memory` with `5` focused actions:

| Action | When It Runs | What It Does |
| :--- | :--- | :--- |
| **`kickstart`** | Turn 1 of a session | Hydrates `projects/<p>/_project.md` pinned invariants, the latest `handoffs/` brief, git drift since the last handoff, and `unpinned_active_count`. |
| **`recall`** | On demand during work | Searches `memories/` via SQLite FTS5 (+ optional Nomic RRF hybrid). Skipped automatically on Turn 1 when `unpinned_active_count` is `0`. |
| **`remember`** | Saving a durable lesson | Writes a surprisal-gated atomic Markdown memory note into `projects/<p>/memories/` with frontmatter metadata and `[[wikilinks]]`. |
| **`update`** | Changing status or revising | Updates an existing memory note's content or gravity state (`pinned`, `active`, `archived`). |
| **`handoff`** | End of a session | Writes a dated, verified handoff brief into `projects/<p>/handoffs/` capturing git HEAD, completed work, and next steps. |

---

## 3. Surprisal-Gated Curation & 3-State Gravity

Not every chat detail belongs in long-term memory. Homunculus keeps vaults lean using two mechanisms:

1. **Surprisal-Gated Curation:** Store only durable, non-obvious invariants, root causes, and architectural decisions—never raw command logs or transient scratch text.
2. **3-State Gravity:**
   - **`pinned`:** Always surfaced in Turn-1 `kickstart` (`_project.md` and pinned invariants).
   - **`active`:** Indexed and retrieved on demand by `recall`. When `unpinned_active_count` is `0`, the agent skips redundant Turn-1 `recall` calls.
   - **`archived`:** Preserved in Markdown for history, excluded from default active recall so stale notes cannot steer current sessions.

---

## 4. Pure SQLite FTS5 vs. Optional CPU Nomic Hybrid Recall

| Mode | Dependencies | Latency & Footprint | Best For |
| :--- | :--- | :--- | :--- |
| **Pure SQLite FTS5** *(default)* | None (Python stdlib) | `< 10 ms` query · `0 MB` extra RAM · `0 VRAM` | Exact symbols, file paths, error codes, and fast zero-setup recall. |
| **FTS5 + Local Embeddings** *(opt-in)* | Local `/v1/embeddings` server (e.g. `nomic-embed-text-v1.5` Q8_0 on CPU `-ngl 0`) | `~200 MB` system RAM · `0 MB` GPU VRAM | Conceptual queries where wording differs from the original note (Reciprocal Rank Fusion). |

### Enabling Optional CPU Nomic Embeddings

1. Run a local OpenAI-compatible `/v1/embeddings` server (for example `llama-server` with `nomic-embed-text-v1.5` `Q8_0` GGUF and `-ngl 0` so it uses `0` GPU VRAM).
2. Configure the endpoint via `HOMUNCULUS_EMBED_URL` (e.g. `http://127.0.0.1:8082/v1/embeddings`) and `HOMUNCULUS_EMBED_MODEL`.
3. Rebuild the local index:

```bash
python3 -B -m homunculus memory rebuild-index --memory-root ~/Engineering/memory-v2
```

If the local embedding server is offline, Homunculus falls back transparently to pure SQLite FTS5 with zero errors.

---

## 5. CLI Maintenance Commands

```bash
# Inspect vault status, project counts, and index health
python3 -B -m homunculus memory status --memory-root ~/Engineering/memory-v2

# Audit vault frontmatter, broken links, and entity boundaries
python3 -B -m homunculus memory audit --memory-root ~/Engineering/memory-v2

# Force a clean rebuild of .cache/memory_fts.db from Markdown
python3 -B -m homunculus memory rebuild-index --memory-root ~/Engineering/memory-v2
```
