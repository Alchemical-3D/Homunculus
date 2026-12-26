# 🚀 Homunculus Quick-Start & Setup Guide (`r2.1.1`)

**Pi-First `r2.1.1` Installation, Modular Skill Packs, Writable Memory Vault & Optional CPU Nomic Embeddings**

> [!NOTE]
> **Harness Support Tiers (`r2.1.1`):** **Pi** (`clients/pi/`, default `--client pi`) is the Tier-1 native harness (live-verified on Linux). **Antigravity** (`--client antigravity`) is live-verified on Linux (`MCP` + hooks + zero-frontmatter `AGENTS.md`). **Cursor** (`--client cursor`) and **Generic** (`--client generic`) provide deterministic installer, hook, and MCP layouts verified by unit tests and 7-cell Cross-OS CI (`Linux`, `macOS`, `Windows`).

---

## 1. Prerequisites

- **Python `3.10+`** (stdlib only — `0` pip packages required).
- **Git** (for cloning official release tags and git-drift session handoffs).
- **Linux `bwrap` (`bubblewrap`)** recommended for Copy-on-Write (`bwrap+cow`) sandbox dry-runs (`homunculus_sandbox` falls back cleanly to isolated directory copies on macOS/Windows).
- **Zero external telemetry:** Homunculus never phones home or sends workspace data to external servers.

---

## 2. Official Release Install (Pi-First `r2.1.1`)

Always install from an official release tag (`r2.1.1`) rather than unpinned development branches:

```bash
# 1. Clone the official r2.1.1 release tag
git clone --branch r2.1.1 --depth 1 https://github.com/Alchemical-3D/Homunculus.git ~/Homunculus

# 2. Preview changes first (0 disk mutations)
python3 -B ~/Homunculus/scripts/install.py \
  --client pi \
  --packs core,memory \
  --memory-root ~/Engineering/memory-v2 \
  --dry-run

# 3. Install into Pi (locks runtime read-only via CoreGuard; keeps memory vault writable)
python3 -B ~/Homunculus/scripts/install.py \
  --client pi \
  --packs core,memory \
  --memory-root ~/Engineering/memory-v2
```

### Verify Installation Health

```bash
python3 -B ~/Homunculus/scripts/install.py --inspect
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus status
```

Confirm `--inspect` reports `installed_read_only=True`, your expected `installed_memory_root`, and `in_sync=True` for your install.

### Other Supported Harnesses & Windows PowerShell

- **Antigravity / Cursor / Generic:** Replace `--client pi` with `--client antigravity`, `--client cursor --workspace /path/to/repo`, or `--client generic --workspace /path/to/repo` (and point `PYTHONPATH` to the installed target shown by `--inspect`).
- **Windows PowerShell:** Use the native shim (skips Microsoft Store Python stubs and defaults to `-Client pi`):
  ```powershell
  .\install.ps1 -Client pi -Packs core,memory -MemoryRoot "$HOME\Engineering\memory-v2" -DryRun
  .\install.ps1 -Client pi -Packs core,memory -MemoryRoot "$HOME\Engineering\memory-v2"
  ```

### Standalone MCP Server via PyPI (Optional)

If you only need the `stdio` MCP tools without the Pi extension:

```bash
uvx homunculus-mcp
```

---

## 3. Choosing Modular Skill Packs (`--packs`)

`core` is always installed. Add optional packs as a comma-separated list:

| Pack | Included Skills | When to Enable |
| :--- | :--- | :--- |
| **`core`** *(always on)* | `claim-verification`, `engineering-sandbox`, `pre-commit-gate`, `problem-solve`, `prompt-forge`, `skill-architect` | Every installation — verification, sandboxing, prompt authoring, and safety gates. |
| **`memory`** | `memory` (`homunculus_memory` tool + v2 Obsidian vault) | Persistent cross-session project memory, FTS5/Nomic recall, and git-drift handoffs. |
| **`studio`** | `visual-studio` (`render_diagram.py`, `format_image.py`, `audit_repo_docs.py`) | Engineering SVG diagrams, image cards, and repository doc linting. |
| **`hardware`** | `hardware-cad-inspector` (`inspect_hardware_ecosystem.py`) | STEP/STL outer envelopes, mesh parity, and MCU `.cfg` pinout telemetry. |

Example installing all packs for Pi:

```bash
python3 -B ~/Homunculus/scripts/install.py \
  --client pi \
  --packs core,memory,studio,hardware \
  --memory-root ~/Engineering/memory-v2
```

---

## 4. Initialize Your Writable Memory Vault (v2)

Your memory vault is plain Markdown you own (and can open directly in [Obsidian](https://obsidian.md) or back up in Git). It is **never** locked read-only.

```bash
# Initialize vault root (positional vault directory)
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus memory init ~/Engineering/memory-v2

# Register a project inside the vault (--entity is required for boundary isolation)
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus memory init-project my-project \
  --entity personal \
  --memory-root ~/Engineering/memory-v2

# Check vault health and index status
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus memory status --memory-root ~/Engineering/memory-v2
```

See [Memory & Obsidian Vault Guide](Memory_and_Obsidian_Guide.md) for the full v2 directory structure (`projects/<p>/_project.md`, `memories/`, `handoffs/`, `global/`), real-time reconsolidation, and primary CPU Nomic + `fts5_fallback` behavior.

---

## 5. Local `0 VRAM` CPU Nomic Embeddings (Primary) & FTS5 Fallback

Homunculus enables local Nomic embeddings **by default** (`http://127.0.0.1:8085/v1/embeddings`, model `text-embedding-nomic-embed-text-v1.5`) for primary hybrid Nomic + FTS5 RRF recall and up-front reconsolidation (CPU-only `-ngl 0`, `0 MB` GPU VRAM). If the local embedding server is offline (or `HOMUNCULUS_EMBED_ENABLED=0`), Homunculus falls back automatically to pure SQLite FTS5 (`fts5_fallback`) with zero errors.

Override the endpoint with `HOMUNCULUS_EMBED_URL` / `HOMUNCULUS_EMBED_MODEL` if needed, and rebuild `.cache/index.db` anytime:

```bash
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus memory rebuild-index --memory-root ~/Engineering/memory-v2
```

---

## 6. Upgrading & Clean Uninstall

- **Upgrade:** Pull the new release tag and run:
  ```bash
  python3 -B ~/Homunculus/scripts/install.py \
    --client pi \
    --packs core,memory \
    --memory-root ~/Engineering/memory-v2 \
    --upgrade
  ```
  See [HOMUNCULUS_UPDATE.md](../HOMUNCULUS_UPDATE.md) for the full inspection and rollback checklist.
- **Uninstall:** Remove the installed runtime cleanly (your Markdown memory vault is never deleted):
  ```bash
  python3 -B ~/Homunculus/scripts/install.py --client pi --uninstall
  ```
