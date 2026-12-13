<div align="center">

# 🚀 Homunculus Quick-Start & Setup Guide

**Start With Writable Markdown Memory & Deterministic Verification in Minutes — Add Obsidian or CPU Nomic Embeddings Whenever You Are Ready**

[**🏠 Main Landing Page**](../README.md) &nbsp;•&nbsp; [**🧠 Memory & Obsidian**](Memory_and_Obsidian_Guide.md) &nbsp;•&nbsp; [**🧩 Workflows & Packs**](Workflows_and_Skill_Packs_Guide.md) &nbsp;•&nbsp; [**🧭 Commands & Reference**](Commands_and_Reference_Guide.md) &nbsp;•&nbsp; [**❓ FAQ**](FAQ.md) &nbsp;•&nbsp; [**🔄 Update Guide**](../HOMUNCULUS_UPDATE.md)

</div>

---

> [!TIP]
> **How This Page Is Organized**
>
> - **Top Half ([Part 1 — TL;DR Quick Start](#part-1--tldr-quick-start))**: Short, copy-paste installation commands to get running in minutes with zero GPU and zero `pip` installs.
> - **Bottom Half ([Part 2 — Every Setup Question Explained](#part-2--every-ai-guided-setup-question-explained))**: A step-by-step breakdown of every question the AI-guided setup asks—covering editors and CoreGuard, which skill packs fit your work, `obsidian` vs. `headless` memory, and what the optional CPU Nomic embedding model actually does.

---

## Part 1 — TL;DR Quick Start

### Before You Start

- **Python `3.10+`** (uses Python's built-in standard library only—**zero `pip install`**, **zero virtual environments**, and **zero Admin rights**).
- **Any supported OS**: Windows, macOS, or Linux (`0 GB` of GPU VRAM required).
- **Any supported AI editor**: Antigravity, Claude Code, Cursor, or any generic MCP / `AGENTS.md` client.
- **Optional (not required to start)**: [Obsidian](https://obsidian.md) for a visual knowledge graph over your Markdown memory folder, and a tiny local CPU embedding server (such as [`llama.cpp`](https://github.com/ggml-org/llama.cpp), [LM Studio](https://lmstudio.ai), or [Ollama](https://ollama.com) running [Nomic AI](https://www.nomic.ai)'s [`nomic-embed-text-v1.5`](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF)) if you want meaning-based hybrid search alongside [SQLite FTS5](https://www.sqlite.org/fts5.html).

### Pick One Way to Install

Homunculus supports a few install paths so it fits different workflows, though **most users should start with Option 1**:

| Install Path | Best For | What You Get |
| :--- | :--- | :--- |
| **Option 1: AI-Guided Setup *(Recommended)*** | Most users on Windows, macOS, or Linux. | Full plugin (rules, CoreGuard hooks, MCP server, chosen skill packs) + interactive walkthrough, `--dry-run` preview, and memory vault setup. |
| **Option 2: Direct Terminal Script** | Users who prefer running commands themselves. | Exact same full plugin via `install.sh`, `install.ps1`, or `scripts/install.py` (`--check`, `--dry-run`, and `--uninstall` built in). |
| **Option 3: Standalone PyPI (`uvx`)** | Quick no-clone trial in any MCP client. | Standalone `4`-tool MCP stdio server only (no IDE rules, CoreGuard hooks, or modular skill packs). |

#### Option 1 — AI-Guided Setup *(Recommended — Official Release)*

1. Clone the latest official release tag *(or download the verified archive from **[GitHub Releases](https://github.com/Alchemical-3D/Homunculus/releases/latest)**)*:
   ```bash
   git clone --branch r1.1.2 https://github.com/Alchemical-3D/Homunculus.git
   cd Homunculus
   ```
2. Open a chat in your AI editor inside the `Homunculus` folder and paste:
   ```text
   Please read HOMUNCULUS_START_HERE.md and walk me through setting up Homunculus on this machine.
   ```
3. Your assistant confirms you are on an official tagged release (`Phase 0`), checks Python `3.10+`, inspects existing clients, walks you through four plain choices (all explained in [Part 2](#part-2--every-ai-guided-setup-question-explained) below), previews the install with `--dry-run`, initializes your memory vault, and runs the offline checks.

> [!NOTE]
> **No `git` Installed — Or Pointing Your AI at GitHub Directly?**
>
> - **Release Archive (No `git`)**: Download `homunculus-r1.1.2.tar.gz` (or `.zip`) and `SHA256SUMS.txt` from **[GitHub Releases](https://github.com/Alchemical-3D/Homunculus/releases/latest)**, verify the checksum, extract the folder, and run Option 1 or Option 2 from inside it.
> - **Bleeding-Edge `main` *(Contributors & Testers Only)***: Omit `--branch r1.1.2` only if you intentionally want unreleased development commits from `main`. Even if you hand an AI agent the GitHub URL of `HOMUNCULUS_START_HERE.md`, Phase 0 directs it to acquire the latest official release locally first rather than installing off web pages or `main`.

#### Option 2 — Direct Terminal Install *(Manual — Official Release)*

Every command below supports `--dry-run` (`-DryRun` in PowerShell) to preview exact file destinations before writing a single byte.

```bash
# Clone the latest official release tag (or extract the GitHub Release archive)
git clone --branch r1.1.2 https://github.com/Alchemical-3D/Homunculus.git
cd Homunculus

# Linux / macOS (check Python 3.10+, preview, then install)
bash install.sh --check
bash install.sh --client antigravity --packs core,studio --dry-run
bash install.sh --client antigravity --packs core,studio
# Or install every pack: bash install.sh --client antigravity --packs all
```

```powershell
# Windows PowerShell (automatically skips Microsoft Store Python stubs)
.\install.ps1 -Check
.\install.ps1 -Client antigravity -Packs core,studio -DryRun
.\install.ps1 -Client antigravity -Packs core,studio
```

```bash
# Other clients (Claude Code, Cursor, Generic MCP / AGENTS.md)
bash install.sh --client claude --packs all
bash install.sh --client cursor --packs core --workspace /path/to/workspace
bash install.sh --client generic --packs core --workspace /path/to/workspace
```

#### Option 3 — Standalone MCP Server via PyPI *(No Clone)*

```bash
uvx homunculus-mcp
```

*(Runs the pure-stdlib `4`-tool MCP stdio server directly from PyPI `homunculus-mcp`. Use Options 1 or 2 whenever you want the full editor rules, CoreGuard hooks, and modular skill packs.)*

### Initialize Your Writable Memory Folder & Verify

If you used Option 1 (AI-Guided Setup), your assistant handles this step for you. If you installed manually via Option 2, create your writable Markdown memory folder (`--mode obsidian` or `--mode headless`):

```bash
python3 -B -m homunculus memory --memory-root /path/to/workspace/memory init --mode obsidian
```

Place a small `.homunculus.json` file in your workspace root pointing to that folder:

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

Restart your AI editor (or open a **fresh chat**) so the `homunculus` MCP server and `homunculus-guard` hook load cleanly, then verify:

```bash
python3 -B -m homunculus status
```

---

## Part 2 — Every AI-Guided Setup Question Explained

When you run AI-Guided Setup (`HOMUNCULUS_START_HERE.md`), your assistant inspects your machine first (read-only) and walks you through **four straightforward questions** before writing anything. Here is what every single option means, along with how to pick the right choice for your setup.

### Question 1: Target AI Client & Install Location (`antigravity` / `claude` / `cursor` / `generic`)

Your assistant asks which AI editor you use so it can install Homunculus's plugin files, MCP server wiring, and rules into that editor's exact folder without disturbing sibling plugins (such as Apprentice):

| Client Choice | Installed Runtime Location (Linux / macOS) | Additional Rule Export |
| :--- | :--- | :--- |
| **`antigravity`** | `~/.gemini/config/plugins/homunculus` *(Windows: `%USERPROFILE%\.gemini\config\plugins\homunculus`)* | Loaded natively via plugin `rules/AGENTS.md`. |
| **`claude`** | `~/.claude/plugins/homunculus` *(Windows: `%USERPROFILE%\.claude\plugins\homunculus`)* | Automatically exports `~/.claude/rules/homunculus.md` (plus optional project rule via `--workspace`). |
| **`cursor`** | `~/.cursor/homunculus` | Optional `--workspace` exports `.cursor/rules/homunculus.mdc` into your project. |
| **`generic`** | `~/.local/share/homunculus` | Optional `--workspace` exports `AGENTS.md` into your project. |

> [!NOTE]
> **What Is CoreGuard (`0444` Read-Only Engine vs. `100%` Writable Memory)?**
>
> During setup preview, you will see that Homunculus locks its *installed runtime folder* read-only (`0444`) with CoreGuard, while leaving your Git checkout and `<memory_root>/` **`100%` writable**. That split exists on purpose: locking the installed engine stops an AI from accidentally rewriting its own safety hooks or fact-checker mid-chat, while leaving your notes completely unlocked so you always own and edit your memory freely.

---

### Question 2: Modular Skill Packs (`--packs`)

Homunculus keeps your AI editor lean by always installing **8 essential Core workflows (`core`)** and letting you snap in up to **4 optional domain packs** (`studio`, `hardware`, `learning`, `voice`) only when they fit what you actually build.

**What `core` (always included) gives you out of the box:**
- **`project-memory` & `session-handoff`**: Persistent writable Markdown memory, pre-edit trap warnings (`preflight`), manual dated session handoffs, and Two-Phase `kickstart` with a Restart Q&A.
- **`claim-verification` & `pre-commit-gate`**: Deterministic fact-checking (`homunculus_verify` `VRF-<12hex>` receipts) plus secret, PII, and cross-client firewall scans (`homunculus_audit`) before commit or push.
- **`engineering-sandbox`, `subagent-orchestrator`, `skill-architect` & `/problem-solve`**: Copy-on-Write safe script testing (`bwrap`/APFS/copy), parallel read-only research, custom skill hygiene, and empirical root-cause debugging.

#### How to Pick Your Optional Packs

| Pack | What It Adds | Pick It If... | Skip It If... |
| :--- | :--- | :--- | :--- |
| **`studio`** | Repo doc & link auditing (`audit_repo_docs.py`), rounded-corner `#FFFFFF` image cards (`format_image.py`), and collision-checked SVG architecture diagrams (`visual-studio`). | You maintain GitHub READMEs, assembly guides, BOMs, or technical diagrams. | You only write internal code and rarely author public docs or diagrams. |
| **`hardware`** | Pure-Python STEP/STL 3D CAD outer bounding boxes, closed-mesh volumes (`cm³`), STEP<->STL parity checks, and [Klipper](https://www.klipper3d.org) `.cfg` pinout extraction. | You design 3D-printed/mechanical parts, work with CAD files, or tune Klipper firmware. | Your projects are pure software with no CAD meshes or firmware `.cfg` files. |
| **`learning`** | `/teach-me` command that runs inside a throw-away subagent to explain an engineering topic and saves a clean study brief *outside* active project memory (`study_briefs/`). | You like asking for on-the-fly deep explainers without cluttering your active project memory or chat context. | You prefer handling learning questions in separate throw-away chats yourself. |
| **`voice`** | Analyzes your own past writing (blogs, devlogs, Discord posts) so AI-assisted technical docs match your natural rhythm instead of sounding like generic AI prose (`/voice-learn`). | You publish devlogs, blog posts, or open-source docs and want them to sound like *you*. | You do not care about calibrating prose cadence to a personal writing corpus. |
| **`all`** | Installs `core` plus all `4` optional packs above. | You do a mix of software, docs, hardware, or want everything ready to try. | You want the smallest possible skill footprint (`core` only). |

**Can I change packs later?** Yes. Re-run the installer with a different `--packs` list anytime, and future updates via `--sync-installed` automatically remember and preserve whichever packs you chose.

---

### Question 3: Memory Mode (`obsidian` vs. `headless`) & Folder Location

Your assistant asks where your `<memory_root>/` folder should live (for example `<workspace>/memory`) and whether to initialize it in **`obsidian`** or **`headless`** mode.

Both modes create the **exact same plain-text, Git-friendly Markdown folders** (`Projects/`, `Standards_and_Specs/`, `Principles/`, `Tasks/`, `Profile/`), with zero proprietary database lock-in:

- **Choose `headless`** if you live in your code editor or terminal and do not plan to open your notes in Obsidian. Everything stays clean, lightweight Markdown you can read and edit in any text editor.
- **Choose `obsidian`** if you already use [Obsidian](https://obsidian.md) (or want a visual way to browse your engineering brain later). It adds standard `[[wikilinks]]` and YAML frontmatter so opening `<memory_root>/` as an Obsidian Vault gives you a live, clickable knowledge graph connecting project hubs, pinned traps, specs, and promoted principles—and it still works as plain Markdown in any editor even if you never open Obsidian.

> [!TIP]
> **Quick Sync Tip for `.cache/`**
>
> Homunculus stores its disposable search index at `<memory_root>/.cache/memory_fts.db`. Keep `.cache/` out of Git (`.gitignore`) and out of Obsidian Sync—if you move your Markdown folder to a second computer, Homunculus rebuilds the search cache automatically on the first call in under `5 ms`.

---

### Question 4: Search Mode — Pure SQLite FTS5 vs. Optional CPU Nomic Embeddings

This is the question most newcomers ask about, since terms like *"FTS5"*, *"embeddings"*, *"Nomic"*, and *"RRF"* can feel unfamiliar if you don't work on search engines. Here is what each one actually means.

#### What Memory Search Does
As your engineering memory grows across weeks and months, Homunculus cannot dump every saved note into every new chat—that would waste context and bring in irrelevant clutter. Instead, whenever you start a session or ask about a subsystem, Homunculus searches `<memory_root>/` locally and hands your AI only the highest-signal notes and warnings.

#### Option A: Pure [SQLite FTS5](https://www.sqlite.org/fts5.html) *(Default Out of the Box)*
- **What it is**: Full-text keyword search built straight into Python's standard `sqlite3` library—**zero extra downloads, zero background services, `0 MB` extra RAM, and `0 VRAM`**.
- **Think of it like**: A lightning-fast **index at the back of a textbook** (`< 10 ms`).
- **Where it shines**: Exact filenames (`power_ctrl.py`), part numbers (`M3x8 SHCS`), error strings, and lesson IDs (`LL-07`).
- **Its one blind spot**: If you search using completely different words than the note you wrote three months ago, keyword matching alone might not realize both sentences describe the same problem.

#### Option B: FTS5 + Optional CPU Nomic Embedding Model *(Opt-In Hybrid Search)*
- **What is an "embedding model"?** Unlike a chat AI (such as Claude, Gemini, or a local LLM), an embedding model **never chats, never writes code, and never answers questions**. Its only job is to read a sentence and turn its **meaning** into a set of number coordinates—think of it like a smart librarian who groups notes by *what physical or software problem they describe*, even when the wording is completely different.
- **Concrete everyday example**: Suppose three months ago you solved a mechanical snag and saved:
  > `LL-07 [TRAP]: Linear rail burr causes carriage hang under belt tension`
  Today you open a fresh chat and ask:
  > *"Why did the X-axis stall whenever the toolhead changed direction?"*
  Notice those two sentences share **zero identical words**. Pure keyword search (FTS5) can miss `LL-07`, whereas Nomic sees that *"X-axis stall on direction change"* means the same thing as *"linear rail carriage hang"* and pulls `LL-07` straight to `#1`.
- **How Homunculus combines both (`RRF`)**: Homunculus does **not** replace FTS5 with Nomic—it runs **both** at once and blends their rankings using **Reciprocal Rank Fusion (RRF)** (`1 / (k + rank)`), then boosts `pinned` invariants (`1.50x`) and `TRAP` warnings (`1.25x`). That way exact IDs stay razor-sharp *and* differently worded questions still hit the right memory.
- **Why does it run on CPU (`0 VRAM`) instead of a GPU?** Embedding short Markdown notes is tiny math compared to running a chat model. [Nomic AI](https://www.nomic.ai)'s open-weights [`nomic-embed-text-v1.5`](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF) (`Q8_0` GGUF, `~140 MB` download from [Hugging Face](https://huggingface.co)) runs cleanly on a normal **CPU (`-ngl 0`)** using roughly **`~200 MB` of system RAM** and **`0 MB` of GPU VRAM**. That means it works on CPU-only laptops, never competes with CAD or games, and leaves **`100%` of your graphics card VRAM free** if you also run **Apprentice**.
- **Zero-risk offline fallback**: If you stop the CPU embedding service or unplug a laptop, Homunculus tests the single query first and drops silently back to Pure FTS5 with zero hangs or errors.

#### How to Decide Between Pure FTS5 and CPU Nomic
- **Pick Pure FTS5 right now** if you want the fastest zero-service setup—you can enable Nomic anytime later without reorganizing a single note.
- **Add CPU Nomic** (now or down the road) if you track long-running multi-week projects and want Homunculus to connect ideas across different wording automatically.

<details>
<summary><strong>Expand: Quick Setup for Optional <code>0 VRAM</code> CPU Nomic Embeddings</strong></summary>

1. Download `nomic-embed-text-v1.5.Q8_0.gguf` (`~140 MB`) from Nomic AI's official Hugging Face repo: [`nomic-ai/nomic-embed-text-v1.5-GGUF`](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF).
2. Run it on CPU (`-ngl 0`, `0 VRAM`) on local loopback using [`llama-server`](https://github.com/ggml-org/llama.cpp) *(or point `endpoint` at [LM Studio](https://lmstudio.ai) `:1234` or [Ollama](https://ollama.com) `:11434`)*:
   ```bash
   llama-server \
     -m /path/to/nomic-embed-text-v1.5.Q8_0.gguf \
     --embedding \
     --pooling mean \
     -ngl 0 \
     --host 127.0.0.1 \
     --port 8085
   ```
3. Flip `"enabled": true` inside `.homunculus.json` and run `python3 -B -m homunculus status` to confirm `FTS5+embed`. See the **[🧠 Memory & Obsidian Guide](Memory_and_Obsidian_Guide.md#4-setting-up-optional-0-vram-cpu-nomic-embeddings)** for the full walkthrough.

</details>

---

### Quick Clarification: Full Plugin Install vs. `uvx homunculus-mcp`

Users sometimes ask why both a Git clone installer and a PyPI `uvx` command exist:

| Aspect | Full Plugin Install (`HOMUNCULUS_START_HERE.md` / `install.sh` / `install.ps1`) | Standalone PyPI (`uvx homunculus-mcp`) |
| :--- | :--- | :--- |
| **Setup Effort** | One clone + one command (or AI-guided walkthrough). | Zero clone—run straight from PyPI in any MCP client config. |
| **What It Includes** | All `4` MCP tools **plus** always-on editor rules, CoreGuard `0444` safety hooks, Project State Ledger, and all chosen modular skill packs. | The `4` pure-stdlib MCP tools (`homunculus_memory`, `homunculus_verify`, `homunculus_audit`, `homunculus_sandbox`) over stdio only. |
| **Best Choice For** | Daily engineering work in Antigravity, Claude Code, or Cursor so memory, handoffs, and safety checks run automatically. | Quick evaluation or custom MCP hosts where you manage your own rules and workflows. |

---

## Part 3 — What Your First Session Looks Like & Maintenance

### Everyday Prompts

Once installed, just chat normally. Homunculus works quietly behind your everyday engineering conversation:

| What You Ask Your AI | What Homunculus Does Behind the Scenes |
| :--- | :--- |
| *"Initialize Homunculus memory for my project `MyApp` under entity `MyOrg`."* | Creates `Projects/MyApp/MyApp.md` (`AUTO-TREE` + pointer), `_Lessons_Learned.md`, `Quarantine/`, `Handoffs/MyApp/`, and `Tasks/MyOrg_Tasks.md`. |
| *"Kickstart `MyApp`—we're working on the power supply controller today."* | Runs `session-handoff` (`kickstart`): hydrates the newest (or forked) dated handoff + referenced context, reconciles interim Git/memory drift, and opens with a targeted Restart Q&A before editing. |
| *"Check for traps before I edit `src/power_ctrl.py`."* | Runs `preflight` on that exact path and flags file-bound `[TRAP]` and `[DEAD-END]` guardrails *before* any edit happens. |
| *"Save a TRAP lesson so we never repeat that SPI pull-up timing bug."* | Appends a structured lesson to `_Lessons_Learned.md` and updates `.cache/memory_fts.db` automatically in `< 5 ms`. |
| *"Verify my updated `README.md` against the real code and hardware specs."* | Runs `homunculus_verify` across every number, `[CALC]` equation, and `#L` anchor, returning a cryptographic `VRF-<12hex>` receipt. |
| *"Save a session handoff for `MyApp` and sync the repo tree."* | Runs `session-handoff`: compiles a rich, deep-linked Markdown handoff to `Handoffs/MyApp/YYYY-MM-DD_HHMM_<slug>.md`, verifies it via `homunculus_verify`, updates the hub pointer, and refreshes `AUTO-TREE`. |
| *"Run pre-commit safety checks before I push this release."* | Runs `homunculus_audit` for secrets, PII, compartment boundaries, and zero-pip portability, syncs `AUTO-TREE`, and runs vault hygiene (`audit`). |

### Updating & Clean Uninstall

- **Updating Homunculus Later**: Open a fresh chat and ask your AI to follow **[🔄 HOMUNCULUS_UPDATE.md](../HOMUNCULUS_UPDATE.md)** (4-wave, compaction-safe upgrade with `--inspect`, `--sync-installed`, rollback anchors, and [`CHANGELOG.md`](../CHANGELOG.md)).
- **Clean Uninstall**: Removes **only** the installed runtime copy—your Git repo and `<memory_root>/` Markdown files are **never** touched:
  ```bash
  # Linux / macOS
  bash install.sh --client antigravity --uninstall

  # Windows PowerShell
  .\install.ps1 -Client antigravity -Uninstall

  # Direct Python (any OS)
  python3 -B scripts/install.py --client antigravity --uninstall
  ```

***
*Documentation prepared with AI editorial assistance • Engineered & maintained by [Alchemical-3D](https://github.com/Alchemical-3D).*
