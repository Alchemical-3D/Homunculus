# 🧠 Homunculus Memory & Obsidian Vault Guide (`r2.2.0`)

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

- **Writable by you, never locked by CoreGuard:** Edit notes directly in Obsidian or any text editor whenever you want to refine wording or reorganize tags.
- **Disposable cache:** `.cache/index.db` stores packed `float32` Nomic vectors and SQLite FTS5 tables. Rebuild it cleanly from Markdown at any time with `python3 -B -m homunculus memory rebuild-index`, and never commit `.cache/` to Git.
- **Entity & compartment isolation:** Frontmatter `entity:` and `compartment:` (`private`, `public`, `cleanroom`) keep personal, client, and open-source vaults strictly separated.

---

## 2. The 6 Memory Actions (`homunculus_memory`) & How To Use Them

When the `memory` pack is installed (`--packs core,memory`), Homunculus exposes `homunculus_memory` with `6` focused actions. You do not need to memorize raw JSON payloads to use them. In Pi, you have native slash commands, while in Antigravity, Cursor, or any generic MCP client, you can ask in plain English or invoke `homunculus_memory` directly.

| Action | How You Trigger It | When to Use It | What It Does |
| :--- | :--- | :--- | :--- |
| **`kickstart`** | Pi: `/kickstart [project] [query]`<br>MCP / Chat: "Kickstart this project" | Turn 1 of every session, or after switching repos | Loads `projects/<p>/_project.md` pinned invariants in full, the full latest `handoffs/` brief, live git drift (harvesting `fix:`/`revert:`/`BREAKING` stubs), `unpinned_active_count`, `reference_count`, `staged_count`, and `stale_handoff_refs`. |
| **`recall`** | MCP / Chat: "Recall traps for `<file>`" or "Check memory for `<topic>`" | On demand before risky edits, debugging, or hardware/config changes | Searches `memories/` + `global/` via Nomic + FTS5 RRF (`fts5_fallback` offline), plus priority-capped `references/` (`<= 2` hits, `<= 35%` of `char_budget`). Passing `file_path` boosts notes linked to that file. |
| **`remember`** | Pi: `/remember <lesson>`<br>MCP / Chat: "Remember this trap/decision" | Right after solving a non-obvious bug or locking an invariant | Previews up-front Nomic reconsolidation (`dry_run=True`) so you catch duplicates or conflicts before writing an atomic `trap`, `decision`, `invariant`, or `pattern` note into `projects/<p>/memories/` (or `global/`). |
| **`update`** | MCP / Chat: "Update `MEM-...`" or "Retire/pin `MEM-...`" | When a rule evolves, moves files, or becomes obsolete | Edits a note's body, files, or tags in place, or changes its YAML `status` (`pinned`, `active`, `superseded`, `archived`) without creating duplicate cards. |
| **`distill`** | Pi: `/distill <file> [pages] [focus]`<br>MCP / Chat: "Distill `<datasheet>`" | When importing a vendor spec, PDF, Office doc, or long reference | Extracts anchored text (`[p. N]` / `#L`) + `source_sha256`, previews lint/injection warnings and `MEM-*` section conflicts (`dry_run=True`), and writes a compact `REF-<8hex>` sheet to `projects/<p>/references/` only after your approval (`dry_run=False`). |
| **`handoff`** | Pi: `/handoff [focus]`<br>MCP / Chat: "Wrap up and write a handoff" | End of a session, before switching machines, or at a milestone | Reviews top `1–3` quarantined staged breadcrumbs, previews `1–3` session lessons (`dry_run=True`), and writes a dated handoff into `projects/<p>/handoffs/` capturing live `HEAD` SHA, dirty files, `VRF-` receipts, and next steps. |

### Action-by-Action Practical Guide

#### First-Time Project Onboarding (`/memory onboard` or `init-project`)
Before your first session in a new repository, initialize its vault hub once so Homunculus knows where the repo lives and which isolation boundary applies.
- **Pi:** Run `/memory onboard <project> [repo_path]` (or `/memory init-project <project> --entity <entity> --compartment private|public|cleanroom`).
- **Any client / CLI:** Run `python3 -B -m homunculus memory init-project <project> --entity <entity> --compartment <compartment> --repo-path <path>`.
- **Why it matters:** Homunculus refuses to guess `entity` or `compartment` boundaries. Setting `cleanroom` on a public open-source repo prevents private notes or workstation home paths from bleeding into that project's memory.

#### `kickstart`: Starting Cold Without Re-Reading Old Logs
Run `kickstart` at the start of a session so the agent recovers your real engineering state in one call instead of burning turns grepping git history.
- **Pi:** Type `/kickstart` (auto-detects the active project from your working directory) or `/kickstart MyProject thermal limits`.
- **Antigravity / Cursor / Chat:** Ask *"Kickstart `<project>`"* or let the session-start rule call `homunculus_memory(action="kickstart", project="<project>")`.
- **How to read the result:** Check `pinned_invariants` for non-negotiable rules, `latest_handoff` for where the last session stopped, and `git_drift` for commits that landed since that handoff. If `unpinned_active_count` is `0`, skip an extra Turn-1 `recall` call. Treat any ID inside `stale_handoff_refs` as retired.

#### `recall`: Checking Past Traps Before Touching Fragile Files
Use `recall` whenever you are about to modify sensitive code, pinouts, build scripts, or release policies, or when a familiar failure mode pops up.
- **Targeted file preflight:** Ask the agent to recall memory for a specific file (`homunculus_memory(action="recall", project="<project>", query="...", file_path="path/to/file.py")`). Passing `file_path` boosts notes whose `files:` frontmatter points to that file or directory.
- **Cross-project rules (`global`):** Calling `recall` inside a project automatically searches both `projects/<p>/memories/` and `global/`. Calling `recall` from an umbrella directory (with `project="global"` or omitted) searches `global/` only so unrelated private projects stay firewalled.
- **Whole-note packing:** `recall` packs complete notes within `char_budget` (`12000` default, up to `64000`) instead of slicing notes mid-body. If additional matches did not fit, inspect `omitted_candidates` and fetch them with a tighter query or larger `char_budget`.

#### `remember`: Capturing Costly Lessons Without Vault Bloat
Only save high-surprisal lessons you would hate to rediscover next month: subtle hardware traps, non-obvious build workarounds, architectural invariants, or settled design decisions. Skip routine code facts you can read directly from the repo.
- **Pi:** Type `/remember Never run bwrap without checking EROFS mount status on immutable installs`.
- **Antigravity / Cursor / Chat:** Ask *"Remember this trap for `<project>`"* (or *"Save this to global memory"* for OS/workstation rules).
- **Safe two-step preview:** Homunculus previews the write with `dry_run=True` first, showing any Nomic `>= 0.80` advisory or `>= 0.86` conflict matches before touching Markdown. Approve the write once the preview looks clean.

#### `update`: Keeping Existing Rules Accurate Over Time
Requirements change, files move, and old workarounds stop applying. Instead of piling contradictory notes into `memories/`, evolve the existing note directly.
- **In-place edits:** Ask *"Update `MEM-1234abcd` to add the new file path to its files list and tighten the checklist."*
- **Status changes:** Promote a critical lesson to `status="pinned"` so every future `kickstart` loads it automatically, or flip a retired note to `status="archived"` (or `superseded` via `remember(..., supersedes="MEM-...")`) so it stops cluttering active recall.

#### `distill`: Turning Datasheets & Long Specs Into Searchable Reference Sheets
Raw PDFs, Office documents, and long markdown manuals waste context window when pasted into chat every session. Use `distill` to compress them into durable, citation-anchored `REF-<8hex>` sheets under `projects/<p>/references/`.
- **Pi:** Type `/distill specs/stepper_driver.pdf 1-12 focus on thermal shutdown and current sense`.
- **Any client:** Extract anchored text and `source_sha256` with `memory extract <file> [--pages 1-12]`, draft the sheet with inline `[p. N]` or `#L` citations plus a `## References` section, and preview via `homunculus_memory(action="distill", ..., dry_run=True)`.
- **Warning-first review:** The dry-run preview flags missing citations, suspicious directives, duplicate `source_sha256` sheets, and `section_conflicts` against your active/pinned `MEM-*` notes. Review any bold `⚠` callouts, then confirm `dry_run=False` to write. Distilled sheets never overwrite or supersede your `MEM-*` invariants.

#### `handoff`: Clean Session Transitions & Git Drift Anchors
Close out a working block with `handoff` so tomorrow's session (or another machine/model) resumes on exact ground truth instead of vague summaries.
- **Pi:** Type `/handoff` or `/handoff focus on RC packaging blockers`.
- **Antigravity / Cursor / Chat:** Ask *"Run a handoff for `<project>`."*
- **What happens:** Homunculus checks whether any quarantined `staged_candidates` were harvested, proposes `1–3` high-surprisal lessons to promote via `remember(..., dry_run=True)`, and drafts a dated brief with live `HEAD` SHA, dirty file status, `VRF-` receipts, and concrete next steps. Nothing writes to Markdown until you confirm once.

---

## 3. Typical Day-in-the-Life Session Loop

Most individual workflows follow four lightweight beats:

1. **Start:** Run `/kickstart` (or let Turn-1 `kickstart` fire). You immediately get pinned invariants, the latest handoff, and any git commits that happened outside the agent.
2. **Work & Preflight:** Before touching tricky code or hardware settings, ask for a `recall` with `file_path`. When you hit a genuinely painful trap or lock in a decision, save it with `/remember` (or wait until wrap-up).
3. **Import Specs When Needed:** Whenever a new PDF datasheet, BOM spec, or protocol doc enters the project, run `/distill` once so future `recall` calls pull cited facts without reloading the whole document.
4. **Wrap Up:** Run `/handoff` before closing your terminal or switching tools. Approve the `1–3` distilled takeaways and dated handoff brief in one shot.

---

## 4. Proactive Reconsolidation, Full-Body Reads & Soft Note Sizing

![Proactive Real-Time Reconsolidation](images/diagram_memory_reconsolidation.svg)

Instead of dumping write-behind logs until a vault grows contradictory, Homunculus challenges every new memory **up front across Nomic vectors**:

- **`>= 0.80` (Advisory):** Surfaces close matches so you can evolve the existing rule in place via `update(id="MEM-...")`.
- **`>= 0.86` (Conflict Gate):** Blocks duplicate or conflicting writes until you pass `supersedes="MEM-..."` (atomically marking the old note `status: superseded` + `superseded_by`) or `force_new=True` when genuinely distinct.

Every note carries one of `4` YAML frontmatter statuses:
- **`pinned`:** Always surfaced in Turn-1 `kickstart` (keep pinned notes high-signal and focused).
- **`active`:** Indexed and retrieved on demand by `recall`.
- **`superseded`:** Atomically retired by a newer note (`superseded_by`), and flagged in `stale_handoff_refs` so old rules are never revived.
- **`archived`:** Preserved in Markdown history and excluded from default active recall.

### Full-Body Reads & Soft Write-Time Size Advisories

Homunculus avoids silent mid-sentence truncation on reads while nudging you to keep notes crisp when writing:

- **Zero silent clipping on reads:** `kickstart` returns full pinned invariants and the full latest handoff brief without chopping bodies at a hidden character ceiling. During `recall`, notes pack on whole-note boundaries inside `char_budget` (`12000` default, `64000` max), while overflow matches appear cleanly in `omitted_candidates` instead of being sliced in half.
- **Non-blocking write advisories:** `remember`, `update`, and `handoff` never hard-reject or truncate a long note. When a body exceeds the recommended length (`1500` chars for `pinned`, `3000` chars for `active`, `4000` chars for `handoff`), the tool returns a soft `size_advisory` so you can tighten it or split it into a reference sheet if you want.

---

## 5. Primary `0 VRAM` CPU Nomic Embeddings + Automatic FTS5 Fallback

Nomic embeddings are **enabled by default** (`EmbedConfig.enabled = True`, pointing at `http://127.0.0.1:8085/v1/embeddings` with `text-embedding-nomic-embed-text-v1.5`):

| Mode | Footprint | Behavior |
| :--- | :--- | :--- |
| **Primary: Local CPU Nomic + FTS5 RRF** *(default when server is up)* | CPU-only (`-ngl 0`) · `0 MB` GPU VRAM | Powers hybrid Nomic + FTS5 Reciprocal Rank Fusion recall and live `>= 0.80` / `>= 0.86` doc-to-doc reconsolidation. |
| **Fallback: Pure SQLite FTS5 (`fts5_fallback`)** *(automatic when offline)* | `0` extra software · `0 MB` extra RAM · `< 10 ms` | Activates automatically with zero errors if the local embedding server is offline or `HOMUNCULUS_EMBED_ENABLED=0`. |

### Running Local CPU Nomic & Rebuilding `.cache/index.db`

Start your local OpenAI-compatible embeddings endpoint at `http://127.0.0.1:8085/v1/embeddings` (for example, `llama-server` with `nomic-embed-text-v1.5` `Q8_0` GGUF and `-ngl 0`), or override `HOMUNCULUS_EMBED_URL` and `HOMUNCULUS_EMBED_MODEL`. Then rebuild the disposable index:

```bash
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus memory rebuild-index --memory-root ~/Engineering/memory-v2
```

---

## 6. Approval-Gated Distillation & Quarantined Staging

- **Document Distillation (`/distill` -> `projects/<p>/references/`):** Extract anchored text + `source_sha256` via `memory extract`, preview with `distill(..., dry_run=True)` (deterministic citation/injection warnings + `section_conflicts` checks against existing `MEM-*` invariants), inspect any bold `⚠` callouts, and write atomically only after explicit approval (`dry_run=False`). SHA-256 deduplication reads directly from `ref_sheets` synced from canonical Obsidian Markdown, so deleting a sheet in Obsidian clears dedup automatically.
- **Quarantined Staging (`staged_candidates` in `.cache/index.db`):** Deterministic zero-LLM harvesters capture high-surprisal `working_ledger.md` items on cold compaction and `fix:`/`revert:`/`BREAKING` git drift commits into a `14`-day TTL queue (max `20`/project, secret-dropping, anti-amplification `provenance_key` dedup). Staged rows are **never queried by `recall()`** and write **0** vault Markdown files. Instead, the top `1–3` candidates surface during `/handoff` via `memory staged --project <p>` for one-shot promotion or dismissal.

---

## 7. Pi Slash Commands & CLI Maintenance Commands

### Native Pi Slash Commands (`memory` Pack)

| Slash Command | What It Runs |
| :--- | :--- |
| **`/kickstart [project] [query]`** | Hydrates full pinned invariants, latest handoff, and git drift into the session without burning a model turn. |
| **`/remember <lesson>`** | Runs the surprisal check and `dry_run=True` reconsolidation preview before asking to save a note. |
| **`/handoff [focus]`** | Runs the Reflect + Handoff review (checking staged breadcrumbs + proposing `1–3` lessons) before writing. |
| **`/distill <file> [pages] [focus]`** | Extracts anchored text + `source_sha256`, drafts a cited sheet, previews conflicts, and waits for approval. |
| **`/memory status \| audit \| rebuild-index`** | Runs vault health, lint/boundary audit, or index rebuild directly from Pi. |
| **`/memory init-project <proj> ...`** | Initializes a new project hub (`_project.md`, `memories/`, `handoffs/`) directly via CLI. |
| **`/memory onboard <proj> [repo_path]`** | Guided onboarding that confirms `entity`/`compartment`, initializes `_project.md`, and previews starter invariants. |

### Terminal CLI Maintenance Commands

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
