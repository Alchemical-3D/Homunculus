# 🧭 Homunculus Commands, Tools & Reference Guide (`r2.1.2`)

**Complete Surface Reference for MCP Tools, CLI Subcommands, Installer Flags & Pack Scripts**

---

## 1. MCP Tools (`4` Tools)

Homunculus exposes `3` core tools by default (`homunculus_verify`, `homunculus_audit`, `homunculus_sandbox`) and registers `homunculus_memory` when the `memory` pack is enabled.

### 1.1 `homunculus_verify`
Deterministically verifies Markdown docs, BOMs, specs, and reports against workspace sources and produces a cryptographic `VRF-<12hex>` receipt:
- Validates relative file links, `#L` line-range citations, `[CALC]` dimensional math, and structured JSON key-suffix metrics.
- Flags unbacked literals or broken references instead of allowing silent guesswork.
- Run only on authored/modified documentation and spec artifacts, not raw source code.

### 1.2 `homunculus_audit` (`6` Modes)
| `mode` | Purpose |
| :--- | :--- |
| **`boundary_worktree`** | Scans uncommitted working-tree changes for secrets, PII, and cross-entity/compartment violations. |
| **`boundary_staged`** | Scans staged Git changes before commit (`private`, `public`, `cleanroom`). |
| **`boundary_paths`** | Scans an explicit list of file or directory paths for boundary/secret violations. |
| **`portability`** | Audits repo files for hardcoded local paths, user PII, and disallowed pip dependencies. |
| **`repo_docs`** | Runs documentation structure and lint checks across repository Markdown files. |
| **`vrf_staleness`** | Checks existing `VRF-<12hex>` receipts to detect whether cited source files changed since verification. |

### 1.3 `homunculus_sandbox` (`2` Modes)
| `mode` | Purpose |
| :--- | :--- |
| **`status`** | Reports available sandbox backends (`bwrap+cow` on Linux, APFS clone on macOS, isolated copy fallback). |
| **`dry_run`** | Executes a command inside an isolated Copy-on-Write sandbox with `0` live host mutations and returns exit status + transcript. |

### 1.4 `homunculus_memory` (`6` Actions — `memory` Pack)
| `action` | Purpose |
| :--- | :--- |
| **`kickstart`** | Turn-1 hydration: loads `projects/<p>/_project.md`, latest `handoffs/` brief, git drift (harvesting `fix:`/`revert:`/`BREAKING` stubs), `unpinned_active_count`, `reference_count`, and `staged_count`. |
| **`recall`** | Queries `projects/<p>/memories/` + `global/` (plus priority-capped `references/` when `include_references=True`) via primary Nomic + FTS5 RRF (`fts5_fallback` offline); `file_path` boosts linked traps. |
| **`remember`** | Challenges candidates via Nomic reconsolidation (`>= 0.80` advisory / `>= 0.86` conflict gate) before writing to `projects/<p>/memories/`. |
| **`update`** | Modifies an existing memory note or transitions its YAML status (`pinned` / `active` / `superseded` / `archived`). |
| **`handoff`** | Saves a dated, verified session handoff brief into `projects/<p>/handoffs/`. |
| **`distill`** | Approval-gated document distillation (`dry_run=True` default): lints citations/directives, cross-checks sections against active/pinned `memories/`, deduplicates by `source_sha256`, and writes to `projects/<p>/references/` only after approval (`dry_run=False`). |

### 1.5 Native Pi Extension Slash Commands (`clients/pi/`)

When installed with `--client pi`, Homunculus registers lightweight slash commands directly inside Pi (see [Memory & Obsidian Vault Guide](Memory_and_Obsidian_Guide.md) for full memory workflow examples):

| Command | Pack | Purpose |
| :--- | :---: | :--- |
| **`/homunculus [audit]`** | `core` | Displays installed version, active packs, CoreGuard state, worker status, and session counters (`audit` runs `boundary_worktree` on the current repo). |
| **`/kickstart [project] [query]`** | `memory` | Hydrates full pinned invariants, latest handoff brief, and live git drift into the session without consuming a model turn. |
| **`/remember <lesson>`** | `memory` | Previews a candidate atomic memory via `dry_run=True` Nomic reconsolidation before asking to write. |
| **`/handoff [focus]`** | `memory` | Reviews staged breadcrumbs, previews `1–3` session lessons, and drafts a git-anchored handoff for one-shot confirmation. |
| **`/distill <file> [pages] [focus]`** | `memory` | Extracts `#L`/`[p. N]` anchors + `source_sha256`, previews lint/conflict checks, and waits for approval before writing `projects/<p>/references/`. |
| **`/memory <subcommand>`** | `memory` | Runs `status`, `audit`, `rebuild-index`, `init-project <proj> ...`, or guided `onboard <proj> [repo_path]`. |

---

## 2. Terminal CLI (`python3 -B -m homunculus`)

| Subcommand | Description |
| :--- | :--- |
| **`version`** | Prints the installed Homunculus version (`2.1.2`). |
| **`status`** | Reports runtime health, CoreGuard read-only state, installed packs, and memory vault status. |
| **`hook`** | Runs the fast-path lifecycle guard (`homunculus/hook_fastpath.py` + `homunculus/hook.py`). |
| **`mcp`** | Starts the `stdio` JSON-RPC MCP server (`homunculus/mcp_stdio.py`). |
| **`verify`** | CLI wrapper for `homunculus_verify` (`VRF-<12hex>` claim verification). |
| **`audit`** | CLI wrapper for `homunculus_audit` (plus `python3 -B -m homunculus.safety` for pre-push scanning). |
| **`sandbox`** | CLI wrapper for `homunculus_sandbox` (`status` and `dry_run`). |
| **`memory`** | Vault management subcommands listed below. |

### `memory` Subcommands

| Command | Description |
| :--- | :--- |
| **`memory init`** | Initializes a new writable v2 `<memory_root>/` directory. |
| **`memory init-project`** | Creates `projects/<project>/_project.md`, `memories/`, and `handoffs/`. |
| **`memory audit`** | Audits vault frontmatter, `references/`, links, and entity/compartment isolation. |
| **`memory rebuild-index`** | Rebuilds the disposable `.cache/index.db` Nomic vector + SQLite FTS5 index from Markdown. |
| **`memory status`** | Prints vault path, project counts, active/pinned note & reference counts, and index health. |
| **`memory extract`** | Extracts `#L`/`[p. N]`-anchored text and `source_sha256` from text, Office ZIP (`.docx`/`.pptx`/`.xlsx`), or PDF sources (`pdftotext`/`mutool` or `host_multimodal_required`). |
| **`memory staged`** | Lists or clears (`--clear`) quarantined TTL staging candidates for a project inside `.cache/index.db` (invisible to `recall`). |

---

## 3. Installer & Sync CLI (`scripts/install.py`)

All flags supported by `python3 -B scripts/install.py` (and wrappers `install.sh` / `install.ps1`):

| Flag | Description |
| :--- | :--- |
| **`--client`** | Target harness (`pi` [default, Tier-1 live-verified], `antigravity` [live-verified on Linux], `cursor` / `generic` [contract + CI verified]). |
| **`--packs`** | Comma-separated skill packs to install (`core`, `memory`, `studio`, `hardware`, or `all`). |
| **`--target`** | Override the default client installation directory. |
| **`--memory-root`** | Path to your writable v2 Markdown memory vault. |
| **`--workspace`** | Optional workspace path to wire into client configuration. |
| **`--python`** | Explicit Python `3.10+` interpreter path recorded in the install manifest. |
| **`--dev`** | Development mode install (editable/source-linked behavior where supported). |
| **`--upgrade`** | Upgrade an existing client install in place while preserving your memory vault. |
| **`--uninstall`** | Cleanly remove the installed Homunculus runtime (never touches `<memory_root>/`). |
| **`--inspect`** | Read-only inventory of installed clients, versions, `installed_packs`, `installed_memory_root`, `installed_read_only`, and `in_sync` state. |
| **`--sync-installed`** | Re-sync all detected client installs to the current checkout, preserving each client's packs. |
| **`--clean-legacy-symlinks`** | Removes stale legacy v0/v1 symlinks during migration. |
| **`--dry-run`** | Preview every planned filesystem action with `0` disk mutations. |
| **`--check`** | Verify Python `3.10+` version and Homunculus repo package readiness only (use `--inspect` to verify install sync). |
| **`--json`** | Emit machine-readable JSON output for automation and verification scripts. |

---

## 4. Core Skills (`skills/core/` — Always Included)

| Skill / Trigger | Purpose |
| :--- | :--- |
| **`claim-verification`** | Deterministic doc/spec verification (`homunculus_verify`, `VRF-<12hex>`). |
| **`engineering-sandbox`** | Copy-on-Write dry-runs (`homunculus_sandbox`, `0` host mutations). |
| **`pre-commit-gate`** | Batched pre-commit/pre-push safety, portability, and VRF freshness checklist. |
| **`problem-solve`** (`/problem-solve`) | 6-phase, 3-gate empirical root-cause debugging in parallel CoW sandboxes. |
| **`prompt-forge`** (`/prompt-forge`) | Interactive multi-phase prompt launchpad (Monolithic + 4-file Prompt-Kit) with lazy-loaded engineering/maker overlays. |
| **`skill-architect`** | Delta-only skill builder and non-destructive hygiene auditor. |

---

## 5. Pack Utility Scripts (`homunculus/packs/`)

| Script | Pack / Skill | Purpose |
| :--- | :--- | :--- |
| **`audit_repo_docs.py`** | `studio` / `visual-studio` | Deterministic repository Markdown & GFM alert linter. |
| **`render_diagram.py`** | `studio` / `visual-studio` | Publication-grade SVG engineering diagram generator. |
| **`format_image.py`** | `studio` / `visual-studio` | Rounded-corner drop-shadow showcase card formatter. |
| **`inspect_hardware_ecosystem.py`** | `hardware` / `hardware-cad-inspector` | One-pass STEP/STL outer envelopes, mesh parity, and `.cfg` pinout telemetry. |

---

## 6. Configuration & Environment Variables

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| **`HOMUNCULUS_MEMORY_ROOT`** | From install config | Overrides the active writable v2 `<memory_root>/` path. |
| **`HOMUNCULUS_EMBED_ENABLED`** | `true` | Enables primary local Nomic embeddings (`0`/`false` forces `fts5_fallback`). |
| **`HOMUNCULUS_EMBED_URL`** | `http://127.0.0.1:8085/v1/embeddings` | Local OpenAI-compatible embeddings endpoint (CPU Nomic primary). |
| **`HOMUNCULUS_EMBED_MODEL`** | `text-embedding-nomic-embed-text-v1.5` | Model identifier sent to `HOMUNCULUS_EMBED_URL`. |
| **`HOMUNCULUS_PACKS`** | From install manifest | Comma-separated active pack list (enables `homunculus_memory` when `memory` is present). |

Homunculus emits **zero external telemetry** and makes **zero outbound network calls** (only local loopback calls to `HOMUNCULUS_EMBED_URL` unless `HOMUNCULUS_EMBED_ENABLED=0`).
