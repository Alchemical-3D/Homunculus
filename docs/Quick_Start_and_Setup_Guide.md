<div align="center">

# 🚀 Homunculus Quick-Start & Setup Guide

**Start With Writable Markdown Memory & Deterministic Verification in Minutes — Add Obsidian or CPU Nomic Embeddings Whenever You Are Ready**

[**🏠 Main Landing Page**](../README.md) &nbsp;•&nbsp; [**🧠 Memory & Obsidian**](Memory_and_Obsidian_Guide.md) &nbsp;•&nbsp; [**🧩 Workflows & Packs**](Workflows_and_Skill_Packs_Guide.md) &nbsp;•&nbsp; [**❓ FAQ**](FAQ.md) &nbsp;•&nbsp; [**🔄 Update Guide**](../HOMUNCULUS_UPDATE.md)

</div>

---

## 1. What You Need Before Starting

- **Python `3.10+`** (uses Python's built-in standard library only—**zero `pip install`**, **zero virtual environments**, and **zero Admin rights**).
- **Any supported OS**: Windows, macOS, or Linux.
- **Any supported AI editor**: Antigravity, Claude Code, Cursor, or any generic MCP / `AGENTS.md` client.
- **Optional (not required to start)**: [Obsidian](https://obsidian.md) if you want a visual neural graph over your Markdown memory folder, and a lightweight local CPU embedding server (such as [`llama.cpp`](https://github.com/ggml-org/llama.cpp), [LM Studio](https://lmstudio.ai), or [Ollama](https://ollama.com) running [Nomic AI](https://www.nomic.ai)'s [`nomic-embed-text-v1.5`](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF) from [Hugging Face](https://huggingface.co)) if you want meaning-based hybrid search alongside [SQLite FTS5](https://www.sqlite.org/fts5.html).

---

## 2. Path A — Recommended: AI-Guided Interactive Setup

The easiest way to install Homunculus is to let your AI assistant inspect your machine and walk you through each choice safely:

1. Clone or download the Homunculus repository:
   ```bash
   git clone https://github.com/Alchemical-3D/Homunculus.git
   ```
2. Open a chat in your AI editor inside the `Homunculus` folder and paste:
   > *"Please read `HOMUNCULUS_START_HERE.md` and walk me through setting up Homunculus on this machine."*
3. Your assistant checks Python `3.10+`, detects existing clients, walks you through your pack selection (`core` + optional `studio`, `hardware`, `learning`, `voice`), previews the install with `--dry-run`, initializes your memory vault, and runs the offline test suite.

---

## 3. Path B — Direct Terminal Install (Windows / macOS / Linux)

Prefer running the installer yourself? Every command below supports `--dry-run` (or `-DryRun` in PowerShell) to preview exact file destinations before writing a single byte.

### Linux & macOS
```bash
# 1. Check Python 3.10+ readiness
bash install.sh --check

# 2. Preview install (0 disk changes)
bash install.sh --client antigravity --packs core,studio --dry-run

# 3. Install live (locks installed engine 0444; leaves repo & memory 100% writable)
bash install.sh --client antigravity --packs core,studio
# Or install every pack:
# bash install.sh --client antigravity --packs all
```

### Windows (PowerShell)
```powershell
# 1. Check Python 3.10+ readiness (automatically skips Microsoft Store stubs)
.\install.ps1 -Check

# 2. Preview install (0 disk changes)
.\install.ps1 -Client antigravity -Packs core,studio -DryRun

# 3. Install live
.\install.ps1 -Client antigravity -Packs core,studio
```

### Other Clients (`claude`, `cursor`, `generic`)
```bash
# Claude Code
bash install.sh --client claude --packs all

# Cursor (exports .cursor/rules/homunculus.mdc into your workspace)
bash install.sh --client cursor --packs core --workspace /path/to/workspace

# Generic MCP / AGENTS.md client
bash install.sh --client generic --packs core --workspace /path/to/workspace
```

---

## 4. Initialize Your Writable Memory Folder & `.homunculus.json`

Create your dynamic Markdown memory folder (`--mode obsidian` if you plan to open it in Obsidian, or `--mode headless` for plain editor/terminal use):

```bash
python3 -B -m homunculus memory --memory-root /path/to/workspace/memory init --mode obsidian
```

Then place a small `.homunculus.json` in your workspace root pointing to that folder:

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

> [!TIP]
> **Optional: Adding `0 VRAM` CPU Embeddings Later**
>
> You do not need any embedding server to get fast `< 10 ms` recall. Whenever you want meaning-based hybrid search on top of SQLite FTS5, download an open-weights GGUF model from [Hugging Face](https://huggingface.co) (such as [Nomic AI](https://www.nomic.ai)'s [`nomic-embed-text-v1.5-GGUF`](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF)), serve it locally on `127.0.0.1:8085` via [`llama.cpp`](https://github.com/ggml-org/llama.cpp) (or [LM Studio](https://lmstudio.ai) / [Ollama](https://ollama.com)), and flip `"enabled": true` in `.homunculus.json`. See the **[🧠 Memory & Obsidian Guide](Memory_and_Obsidian_Guide.md#4-setting-up-optional-0-vram-cpu-nomic-embeddings)** for exact download links and flags.

Restart your AI editor (or open a fresh chat) so the `homunculus` MCP server and `homunculus-guard` hook load cleanly, then verify:

```bash
python3 -B -m homunculus status
```

---

## 5. What Your First Session Looks Like

Once installed, just chat in plain English. Homunculus works quietly behind your normal engineering conversation:

| What You Ask Your AI | What Homunculus Does Behind the Scenes |
| :--- | :--- |
| *"Initialize Homunculus memory for my project `MyApp` under entity `MyOrg`."* | Creates `Projects/MyApp/MyApp.md` (`AUTO-TREE` + pointer), `_Lessons_Learned.md`, `Quarantine/`, `Handoffs/MyApp/`, and `Tasks/MyOrg_Tasks.md`. |
| *"Kickstart `MyApp`—we're working on the power supply controller today."* | Runs `session-handoff` (`kickstart`): hydrates the newest (or forked) dated handoff + referenced context, reconciles interim Git/memory drift, and opens with a targeted Restart Q&A to clear up conflicts, `[TBD]`s, and direction before editing. |
| *"Check for traps before I edit `src/power_ctrl.py`."* | Runs `preflight` on that exact path and flags file-bound `[TRAP]` and `[DEAD-END]` guardrails *before* any edit happens. |
| *"Save a TRAP lesson so we never repeat that SPI pull-up timing bug."* | Appends a structured lesson to `_Lessons_Learned.md` and updates `.cache/memory_fts.db` automatically in `< 5 ms`. |
| *"Verify my updated `README.md` against the real code and hardware specs."* | Runs `homunculus_verify` across every number, `[CALC]` equation, and `#L` anchor, returning a cryptographic `VRF-<12hex>` receipt. |
| *"Save a session handoff for `MyApp` and sync the repo tree."* | Runs `session-handoff`: compiles a rich, deep-linked Markdown handoff to `Handoffs/MyApp/YYYY-MM-DD_HHMM_<slug>.md` (with embedded memory anchors), verifies it via `homunculus_verify`, updates the hub pointer, and refreshes `AUTO-TREE`. |
| *"Run pre-commit safety checks before I push this release."* | Runs `homunculus_audit` for secrets, PII, compartment boundaries, and zero-pip portability, then updates `SESSION-HANDOFF` and `AUTO-TREE`. |

---

## 6. Updating & Clean Uninstall

- **Updating Homunculus Later**: Open a fresh chat and ask your AI to follow **[🔄 HOMUNCULUS_UPDATE.md](../HOMUNCULUS_UPDATE.md)** (4-wave, compaction-safe upgrade with `--inspect`, `--sync-installed`, rollback anchors, and [`CHANGELOG.md`](../CHANGELOG.md)).
- **Clean Uninstall**: Removes **only** the installed runtime copy—your Git repo and `<memory_root>/` Markdown files are **never** touched:
  ```bash
  # Linux / macOS
  bash install.sh --client antigravity --uninstall

  # Windows PowerShell
  .\install.ps1 -Client antigravity -Uninstall
  ```

***

> ☕ **Support Open-Source Development on Ko-fi**
>
> Homunculus is free and open-source with zero cost to entry. If it has kept your projects organized and your AI honest, consider [leaving a tip on Ko-fi](https://ko-fi.com/alchemical3d)!
>
> [![Ko-Fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/alchemical3d)

***
*Documentation prepared with AI editorial assistance • Engineered & maintained by [Alchemical-3D](https://github.com/Alchemical-3D).*
