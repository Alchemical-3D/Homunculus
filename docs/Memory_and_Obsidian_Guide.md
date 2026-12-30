# 🧠 Homunculus Memory & Obsidian Vault Guide (`r2.1.2`)

**Proactive Obsidian-Native v2 Markdown Vault · Primary `0 VRAM` CPU Nomic Embeddings + Automatic SQLite FTS5 Fallback**

---

## 1. v2 Vault Layout (Plain Markdown You Own)

Homunculus stores all project and workstation memory in a writable, Git-friendly Markdown directory (`<memory_root>/`). Opening it in [Obsidian](https://obsidian.md) gives you a live `[[wikilink]]` knowledge graph with zero vendor lock-in:

```text
<memory_root>/
├── global/                      # Cross-project notes (project="_global", entity: shared; 1-level global/<category>/ + global/references/)
├── Tasks/                       # Optional Obsidian task cards & roadmaps (top-level exempt from unlisted-file audit)
├── Templates/                   # Optional user/Obsidian templates (top-level exempt from unlisted-file audit)
├── projects/
│   └── <project>/
│       ├── _project.md          # Pinned invariants, repo_path, entity & compartment boundary
│       ├── memories/            # Atomic notes (trap, decision, invariant, pattern)
│       ├── references/          # Approval-gated distilled reference sheets (REF-<8hex>, [p. N] / #L citations)
│       └── handoffs/            # Dated session handoff briefs (git HEAD + open work)
└── .cache/
    └── index.db                 # Disposable Nomic vector + SQLite FTS5 index + quarantined TTL staging cache (gitignore this)
```

- **Writable by you, never locked by CoreGuard:** Edit notes directly in Obsidian or any text editor.
- **Disposable cache:** `.cache/index.db` stores packed `float32` Nomic vectors and SQLite FTS5 tables, rebuilt cleanly from Markdown at any time via `python3 -B -m homunculus memory rebuild-index`. Never commit `.cache/` to Git.
- **Entity & compartment isolation:** Frontmatter `entity:` and `compartment:` (`private`, `public`, `cleanroom`) prevent cross-client memory bleed.

---

## 2. The 6 Memory Actions (`homunculus_memory`)

When the `memory` pack is installed (`--packs core,memory`), Homunculus exposes `homunculus_memory` with `6` focused actions:

| Action | When It Runs | What It Does |
| :--- | :--- | :--- |
| **`kickstart`** | Turn 1 of a session | Hydrates `projects/<p>/_project.md` pinned invariants, latest `handoffs/` brief, live git drift (harvesting `fix:`/`revert:`/`BREAKING` stubs), `unpinned_active_count`, `reference_count`, `staged_count`, and `stale_handoff_refs`. |
| **`recall`** | On demand / before risky edits | Searches `memories/` + `global/` via primary Nomic + FTS5 RRF (`fts5_fallback` offline), plus priority-capped `references/` (`include_references=True`, capped at `<= 2` hits / `<= 35%` `char_budget` behind atomic memories). Passing `file_path` boosts linked traps. |
| **`remember`** | Saving a durable lesson | Runs up-front Nomic reconsolidation (`dry_run=True` preview) before writing an atomic `trap`, `decision`, `invariant`, or `pattern` into `projects/<p>/memories/`. |
| **`update`** | Evolving or retiring a note | Edits body/files/tags in place or updates YAML `status` (`pinned`, `active`, `superseded`, `archived`). |
| **`handoff`** | End of a session | Writes a dated, verified handoff brief into `projects/<p>/handoffs/` capturing live `HEAD` SHA, dirty tree, and next steps. |
| **`distill`** | Distilling docs & datasheets | Approval-gated distillation (`dry_run=True` default) that lints citations/directives, cross-checks sections against active/pinned memories, deduplicates by `source_sha256`, and writes to `projects/<p>/references/` only after explicit approval (`dry_run=False`). |

---

## 3. Proactive Real-Time Reconsolidation & 4 Note Statuses

Instead of passively dumping write-behind logs until a vault grows stale and contradictory, Homunculus challenges every new memory **up front across Nomic vectors**:

- **`>= 0.80` (Advisory):** Surfaces close matches so you can evolve the existing rule in place via `update(id="MEM-...")`.
- **`>= 0.86` (Conflict Gate):** Automatically blocks duplicate or conflicting writes until you either pass `supersedes="MEM-..."` (atomically marking the old note `status: superseded` + `superseded_by`) or `force_new=True` when genuinely distinct.

Every note carries one of `4` YAML frontmatter statuses:
- **`pinned`:** Always surfaced in Turn-1 `kickstart`.
- **`active`:** Indexed and retrieved on demand by `recall`.
- **`superseded`:** Atomically retired by a newer note (`superseded_by`); flagged in `stale_handoff_refs` so old rules are never revived.
- **`archived`:** Preserved in Markdown history, excluded from default active recall.

---

## 4. Primary `0 VRAM` CPU Nomic Embeddings + Automatic FTS5 Fallback

Nomic embeddings are **enabled by default** (`EmbedConfig.enabled = True`, pointing at `http://127.0.0.1:8085/v1/embeddings` with `text-embedding-nomic-embed-text-v1.5`):

| Mode | Footprint | Behavior |
| :--- | :--- | :--- |
| **Primary: Local CPU Nomic + FTS5 RRF** *(default when server is up)* | CPU-only (`-ngl 0`) · `0 MB` GPU VRAM | Powers hybrid Nomic + FTS5 Reciprocal Rank Fusion recall and live `>= 0.80` / `>= 0.86` doc-to-doc reconsolidation. |
| **Fallback: Pure SQLite FTS5 (`fts5_fallback`)** *(automatic when offline)* | `0` extra software · `0 MB` extra RAM · `< 10 ms` | Activates automatically with zero errors if the local embedding server is offline or `HOMUNCULUS_EMBED_ENABLED=0`. |

### Running Local CPU Nomic & Rebuilding `.cache/index.db`

Start your local OpenAI-compatible embeddings endpoint at `http://127.0.0.1:8085/v1/embeddings` (e.g. `llama-server` with `nomic-embed-text-v1.5` `Q8_0` GGUF and `-ngl 0`), or override `HOMUNCULUS_EMBED_URL` / `HOMUNCULUS_EMBED_MODEL`, then rebuild the disposable index:

```bash
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus memory rebuild-index --memory-root ~/Engineering/memory-v2
```

---

## 5. Approval-Gated Distillation & Quarantined Staging

- **Document Distillation (`/distill` -> `projects/<p>/references/`):** Extract anchored text + `source_sha256` via `memory extract`, preview with `distill(..., dry_run=True)` (deterministic citation/injection warnings + section conflict checks against existing `MEM-*` invariants), inspect any bold `⚠` callouts, and write atomically only after explicit approval (`dry_run=False`). SHA-256 deduplication reads directly from `ref_sheets` synced from canonical Obsidian Markdown, so deleting a sheet in Obsidian clears dedup automatically.
- **Quarantined Staging (`staged_candidates` in `.cache/index.db`):** Deterministic zero-LLM harvesters capture high-surprisal `working_ledger.md` items on cold compaction and `fix:`/`revert:`/`BREAKING` git drift commits into a 14-day TTL queue (max `20`/project, secret-dropping, anti-amplification `provenance_key` dedup). Staged rows are **never queried by `recall()`** and write **0** vault Markdown files; the top `1–3` candidates surface during `/handoff` via `memory staged --project <p>` for one-shot promotion or dismissal.

---

## 6. CLI Maintenance Commands

```bash
# Inspect vault status, project counts, and Nomic vs. FTS5 fallback health
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus memory status --memory-root ~/Engineering/memory-v2

# Audit vault frontmatter, broken links, secrets, and entity boundaries
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus memory audit --memory-root ~/Engineering/memory-v2

# Force a clean rebuild of .cache/index.db from Markdown (also clears ephemeral staging)
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus memory rebuild-index --memory-root ~/Engineering/memory-v2

# Extract anchored text + SHA-256 from a spec/datasheet for /distill
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus memory extract specs/datasheet.pdf --pages 1-12

# Inspect or clear quarantined staging candidates for a project
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus memory staged --project Demo --memory-root ~/Engineering/memory-v2
```
