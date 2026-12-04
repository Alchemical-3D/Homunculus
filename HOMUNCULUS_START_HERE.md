# Homunculus v2 — AI-Guided Installation Runbook (`HOMUNCULUS_START_HERE`)

> **Recommended Install Method:** Point your AI coding assistant (Antigravity, Claude Code, Cursor, or any `AGENTS.md`-compatible client) directly to this file and ask it to install Homunculus for you.
> **Zero External Dependencies:** Pure Python 3.10+ stdlib (`0` `pip` installs, `0` virtual environments, `0` cloud services required).
> **100% Standalone:** Homunculus operates completely independently of any other plugin or sidecar and composes cleanly alongside other plugins without hook or rule collisions.

---

## Step 1 — Preflight Check (AI Executes)
Verify Python 3.10+ and repository readiness from the Homunculus directory:

```bash
# Linux / macOS
bash ./install.sh --check

# Windows (PowerShell)
pwsh ./install.ps1 --check
```

Expected output: `[OK] Homunculus v2.x ready (Python 3.1x)`.

---

## Step 2 — Confirm Two Quick Choices With the User
Before running the installer, ask the user:
1. **Target Client & Optional Packs:**
   - Detect which client(s) are installed (`antigravity`, `claude`, `cursor`, `generic`).
   - Ask which optional packs to include alongside `core` (always installed: rules, dynamic FTS5 memory, claim verification, pre-commit data/portability gate, CoW sandbox, subagent orchestrator, skill architect):
     - `studio` — engineering READMEs, BOMs, image cards, SVG diagrams (`doc-and-card-studio`, `visual-studio`)
     - `hardware` — pure-stdlib STEP/STL/Klipper `.cfg` inspection (`hardware-cad-inspector`)
     - `learning` — isolated `/teach-me` study briefs (`teach-me`)
     - `voice` — author writing voice/cadence matching (`author-voice-cadence`)
     - Or `all` for every pack.
2. **Dynamic Memory Location (`<memory_root>/`):**
   - Ask whether to initialize a new `memory/` folder (`headless` Markdown or `obsidian` vault) or attach to an existing folder.
   - Ask whether they want **opt-in local semantic embeddings** (e.g., `nomic-embed-text` on `http://127.0.0.1:1234/v1/embeddings` — off by default; pure SQLite FTS5 works out of the box with zero local models).

---

## Step 3 — Run the Installer (AI Executes)
Homunculus copies its runtime into your client's plugin directory and locks **only the installed runtime copy** read-only (`0444`) while leaving your source checkout and `<memory_root>/` **100% writable**:

```bash
# Example: Antigravity with Core + Studio packs
bash ./install.sh --client antigravity --packs core,studio

# Example: Claude Code with all packs
bash ./install.sh --client claude --packs all

# Example: Cursor with workspace .cursor/rules/homunculus.mdc export
bash ./install.sh --client cursor --packs core --workspace /path/to/your/workspace

# Example: Generic client with AGENTS.md export
bash ./install.sh --client generic --packs core --workspace /path/to/your/workspace
```

---

## Step 4 — Initialize Dynamic Memory & Verify
If the user chose to initialize a fresh memory vault:

```bash
python3 -B -m homunculus memory --memory-root /path/to/memory init --mode headless
```

Create `.homunculus.json` in the workspace root pointing to `memory_dir`:

```json
{
  "schema_version": "2.0.0",
  "memory_mode": "headless",
  "memory_dir": "memory",
  "embeddings": {
    "enabled": false,
    "endpoint": "http://127.0.0.1:1234/v1/embeddings",
    "model": "text-embedding-nomic-embed-text-v1.5"
  }
}
```

Restart the AI client so the newly installed plugin hooks (`homunculus-guard`) and warm stdio MCP server (`homunculus`) load cleanly, then verify with:

```bash
python3 -B -m homunculus status
```

---

## Uninstalling
To remove the installed runtime cleanly (your `<memory_root>/` Markdown files are **never** touched):

```bash
bash ./install.sh --client antigravity --uninstall
```
