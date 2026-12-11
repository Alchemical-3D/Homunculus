# 🧬 HOMUNCULUS — START HERE (`AI-Guided Setup, Memory Vault & Deployment Launchpad`)

> [!NOTE]
> **Built for Your AI Agent to Execute — Not a Manual Setup Checklist**
>
> You do not need to work through these phases by hand. This document is a structured setup runbook written specifically for your **AI coding assistant or agent harness** (Antigravity, Claude Code, Cursor, etc.) to execute safely on your behalf—download or clone the **[Latest Release](https://github.com/Alchemical-3D/Homunculus/releases/latest)**, open a chat inside your `Homunculus` folder, and tell your assistant: *"Please read `HOMUNCULUS_START_HERE.md` and walk me through setting up Homunculus on this machine."* *(Even if you point your assistant at this page's GitHub URL directly, Phase 0 below instructs it to acquire the latest official tagged release locally first rather than installing off web pages or bleeding-edge `main`.)*
>
> Your assistant will inspect your machine first, explain each choice in plain English, preview changes with `--dry-run`, and ask your confirmation before writing anything. Everything stays plain and human-readable though, so feel free to use this page as reference material—or jump to the **[Quick-Start & Setup Guide](docs/Quick_Start_and_Setup_Guide.md)** if you prefer running the terminal installer manually.

---

> [!IMPORTANT]
> **AI Agent Bootstrap & Safety Directive (Default Preferred Install Method)**
>
> When a user points you to `HOMUNCULUS_START_HERE.md` (locally or via a GitHub URL), act as their **interactive safety mediator and workspace-setup guide** across Phases 0–6 below.
> - **Release-first acquisition (no web-page installs, no `main` by default)**: Always complete Phase 0 first. NEVER install by curling/copying individual scripts from GitHub web pages (`github.com/.../blob/...` or `raw.githubusercontent.com`), and NEVER install from bleeding-edge `main` unless the user explicitly asks for development builds.
> - **Inspect first, mutate second**: Complete Phase 1 (read-only) and Phase 2 (explicit user confirmation) before writing any plugin or memory files.
> - **Always preview with `--dry-run`**: Never run raw `rm -rf` or `Remove-Item -Recurse` on plugin or client config folders—always deploy through `scripts/install.py` (or `install.sh` / `install.ps1`), which enforces atomic staging, CoreGuard `0444` engine locking, and manifest-tracked cleanup.
> - **Engine vs. Data rule**: Installed runtime files lock read-only (`0444`) under the client's plugin directory, while the user's Git checkout and `<memory_root>/` stay **100% writable**.
> - **Hard boundaries**: Never read or echo secrets/credentials (`.env*`, `~/.ssh/id_*`, `client_secret*.json`), never lock `<memory_root>/` read-only, and never touch sibling plugins (such as Apprentice).

---

## Phase 0 — Official Release Acquisition & Web-Link Guard

Before running Phase 1, verify you are operating inside a local checkout or extracted archive of an **official tagged release (`rX.Y.Z`)** from **[GitHub Releases](https://github.com/Alchemical-3D/Homunculus/releases/latest)**:

1. **If you were given a GitHub URL or are NOT inside a local `Homunculus` folder**:
   - **STOP**—do **not** download individual scripts from `github.com/.../blob/...` or `raw.githubusercontent.com`, and do **not** run bare `git clone` of `main`.
   - Ask the user where they want the local `Homunculus` folder stored (e.g., `~/Projects/Homunculus` or `~/Tools/Homunculus`) and confirm they want the **latest official release** (recommended default) rather than bleeding-edge `main`.
   - Resolve the latest official `rX.Y.Z` release tag (read-only):
     ```bash
     git ls-remote --tags --refs https://github.com/Alchemical-3D/Homunculus.git "refs/tags/r*" | sort -t/ -k3 -V | tail -n 1
     ```
   - Acquire that exact release locally:
     - **With `git` *(Recommended — enables 1-command `HOMUNCULUS_UPDATE.md` upgrades)***:
       ```bash
       git clone --branch <latest_tag> https://github.com/Alchemical-3D/Homunculus.git <destination_dir>
       ```
     - **Without `git` *(Release Archive)***: Download `homunculus-<latest_tag>.tar.gz` (or `.zip`) and `SHA256SUMS.txt` from `https://github.com/Alchemical-3D/Homunculus/releases/tag/<latest_tag>`, verify the SHA-256 checksum, and extract to `<destination_dir>`.
   - **Two-Stage Handoff**: Open and read `HOMUNCULUS_START_HERE.md` **inside `<destination_dir>`** and execute Phases 1–6 strictly from that local release folder.
2. **If you ARE already inside a local `Homunculus` folder**:
   - Check provenance read-only (`python3 -B scripts/install.py --inspect`).
   - If `install_method == "git"` and `git_tag` is `null` (meaning the repo is on `main` or a dev branch) or behind the latest `r*` tag, inform the user clearly and offer to switch to the latest official release tag (`git fetch --tags --quiet && git checkout <latest_tag>`) before installing—staying on `main` only if they explicitly confirm they want bleeding-edge development builds.

---

## Phase 1 — Read-Only Environment & Client Reconnaissance

Run these read-only checks from the `Homunculus` repository root *(swap `python3` for `py -3` or `python` on Windows, skipping Microsoft Store `WindowsApps` stubs)*:

```bash
# 1. Verify Python >= 3.10 and package readiness (pure stdlib)
python3 -B scripts/install.py --check

# 2. Inspect any existing Homunculus client installs & Git provenance (0 mutations)
python3 -B scripts/install.py --inspect
```

Check which AI editors are present on this machine (`~/.gemini`, `~/.claude`, `~/.cursor`), whether an existing `<memory_root>/` folder already exists in the user's workspace, and whether the user already runs a local OpenAI-compatible embedding endpoint (optional).

---

## Phase 2 — Machine-Specific Decision Slices (Confirm With User Once)

Summarize what you detected on **this exact machine**, then walk the user through four quick choices in plain English:

### Slice A — Target AI Client(s) & Destination Path
Confirm which editor harness(es) to wire up and show the exact destination directory:
- `antigravity` -> `~/.gemini/config/plugins/homunculus` *(Windows: `%USERPROFILE%\.gemini\config\plugins\homunculus`)*
- `claude` -> `~/.claude/plugins/homunculus` *(plus automatic non-destructive `~/.claude/rules/homunculus.md` global rule export; Windows: `%USERPROFILE%\.claude\plugins\homunculus`)*
- `cursor` -> `~/.cursor/homunculus` *(plus optional `--workspace` `.cursor/rules/homunculus.mdc` export)*
- `generic` -> `~/.local/share/homunculus` *(plus optional `--workspace` `AGENTS.md` export)*

### Slice B — Modular Skill Packs (`--packs`)
`core` is always included (`project-memory`, `session-handoff`, `claim-verification`, `pre-commit-gate`, `engineering-sandbox`, `subagent-orchestrator`, `skill-architect`, `problem-solve`). Ask which optional packs fit the user's work:

| Pack | Skills Included | Plain-English Benefit |
| :--- | :--- | :--- |
| **`core`** *(always on)* | `project-memory`, `session-handoff`, `claim-verification`, `pre-commit-gate`, `engineering-sandbox`, `subagent-orchestrator`, `skill-architect`, `problem-solve` | Dynamic FTS5 memory, dated `kickstart`/`handoff`, `VRF` claim verification, secret/PII boundary gate, CoW sandbox, parallel research, skill hygiene & empirical `/problem-solve`. |
| **`studio`** | `doc-and-card-studio`, `visual-studio` | Engineering READMEs/BOMs, link & alert audits, `#FFFFFF` showcase cards, and zero-collision SVG diagrams. |
| **`hardware`** | `hardware-cad-inspector` | Pure-stdlib STEP/STL outer envelopes, closed-mesh volumes (`cm³`), STEP<->STL parity, and [Klipper](https://www.klipper3d.org) `.cfg` pinout tables. |
| **`learning`** | `teach-me` | Isolated `/teach-me` throw-away subagent explanations saved cleanly outside active memory (`study_briefs/`). |
| **`voice`** | `author-voice-cadence` | Calibrates technical prose to match your own writing rhythm and cadence (`/voice-learn` diff loop). |
| **`all`** | Every pack above | Full engineering, hardware, documentation, learning, and voice suite. |

### Slice C — Dynamic Memory Mode (`headless` vs. `obsidian`) & Location
Ask where `<memory_root>/` should live (for example `<workspace>/memory`) and which mode they prefer:
- **`headless`**: Clean Git-backed Markdown folder (`Projects/`, `Standards_and_Specs/`, `Principles/`, `Tasks/`, `Profile/`). Great for pure terminal/editor users.
- **`obsidian`** *(Recommended if using [Obsidian](https://obsidian.md))*: Identical writable Markdown layout with Obsidian-friendly `[[wikilinks]]`, YAML frontmatter, and graph-ready Hubs. Opening `<memory_root>/` in Obsidian gives you a live neural knowledge graph with zero lock-in.

### Slice D — Search Mode (Pure FTS5 Default vs. Opt-In `0 VRAM` CPU Embeddings)
- **Pure [SQLite FTS5](https://www.sqlite.org/fts5.html) *(Recommended default to start)***: Zero extra services, `0 MB` extra RAM, `< 10 ms` warm recall for exact IDs, filenames, symbols, and keywords.
- **FTS5 + Optional Local CPU Embeddings *(Opt-In Hybrid RRF)***: Adds meaning-based semantic recall (e.g., matching *"X-axis stall"* to *"linear rail burr carriage hang"*) via Reciprocal Rank Fusion using any OpenAI-compatible local `/v1/embeddings` model—such as [Nomic AI](https://www.nomic.ai)'s open-weights [`nomic-embed-text-v1.5`](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF) from [Hugging Face](https://huggingface.co) served via [`llama.cpp`](https://github.com/ggml-org/llama.cpp), [LM Studio](https://lmstudio.ai), or [Ollama](https://ollama.com) (`~200 MB` RAM, `0 VRAM`)—with automatic fail-fast fallback to pure FTS5 whenever the service is off. *(See [`docs/Memory_and_Obsidian_Guide.md`](docs/Memory_and_Obsidian_Guide.md) for download and setup details.)*

---

## Phase 3 — Safe Dry-Run Preview & Atomic Install

1. **Always preview first** (`0` disk mutations):
   - **Linux / macOS**: `bash install.sh --client <client> --packs <packs> --dry-run`
   - **Windows PowerShell**: `.\install.ps1 -Client <client> -Packs <packs> -DryRun`
   - **Direct Python (any OS)**: `python3 -B scripts/install.py --client <client> --packs <packs> --dry-run`
2. Show the user the exact destination path, pack list, and read-only CoreGuard status from `--dry-run`.
3. **Execute the live install** once confirmed:
   - **Linux / macOS**: `bash install.sh --client <client> --packs <packs>`
   - **Windows PowerShell**: `.\install.ps1 -Client <client> -Packs <packs>`
   - **Direct Python (any OS)**: `python3 -B scripts/install.py --client <client> --packs <packs>`

*(For Cursor, Claude project-scoped, or Generic clients, pass `--workspace /path/to/workspace` / `-Workspace` to export `.cursor/rules/homunculus.mdc`, `.claude/rules/homunculus.md`, or `AGENTS.md` into the workspace.)*

---

## Phase 4 — Initialize Dynamic Memory & Workspace Config

If the user is creating a fresh memory folder, initialize it now:

```bash
python3 -B -m homunculus memory --memory-root /path/to/memory init --mode obsidian
# Or --mode headless
```

Create `.homunculus.json` in the workspace root (leave `embeddings.enabled` as `false` unless the user opted into local CPU Nomic embeddings):

```json
{
  "schema_version": "2.0.0",
  "memory_mode": "obsidian",
  "memory_dir": "memory",
  "embeddings": {
    "enabled": false,
    "endpoint": "http://127.0.0.1:8085/v1/embeddings",
    "model": "nomic-embed-text-v1.5"
  }
}
```

---

## Phase 5 — Offline Verification Gate

Verify the installed client wiring, workspace memory status, and offline test suite:

```bash
# 1. Confirm installed client(s) show in_sync=true, installed_read_only=true, and your chosen packs
python3 -B scripts/install.py --inspect

# 2. Verify workspace memory & embedding discovery (CoreGuard: ON activates from the installed plugin in your next fresh chat)
python3 -B -m homunculus status

# 3. Offline test suite (CoreGuard, FTS5/Nomic memory, verify/audit/sandbox/MCP, installer)
python3 -B -m unittest discover -s tests -p "test_*.py" -v
```

---

## Phase 6 — Next Steps, Future Updates & Clean Uninstall

- **First Session Kickstart**: Once setup passes, tell the user to **open a fresh chat** (or restart their AI editor) so the `homunculus` MCP server, `homunculus-guard` hook, and `rules/AGENTS.md` (with the compact Project State Ledger) load cleanly.
- **Create Your First Project Hub**: Run `homunculus_memory(action="init_project", project="<ProjectName>", entity="<OrgName>")` (or ask your AI to initialize your active project).
- **Future Updates (`HOMUNCULUS_UPDATE.md`)**: Open a fresh chat and ask your AI to follow [`HOMUNCULUS_UPDATE.md`](HOMUNCULUS_UPDATE.md) (4-wave, compaction-safe upgrade with `--inspect`, `--sync-installed`, rollback anchors, and [`CHANGELOG.md`](CHANGELOG.md)).
- **Safe Clean Uninstall** *(never touches `<memory_root>/` Markdown files)*:
  - **Linux / macOS**: `bash install.sh --client <client> --uninstall`
  - **Windows PowerShell**: `.\install.ps1 -Client <client> -Uninstall`
  - **Direct Python (any OS)**: `python3 -B scripts/install.py --client <client> --uninstall`
