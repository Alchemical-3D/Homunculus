<div align="center">

# 🧬 Homunculus

**Stop AI Hallucinations, Fresh-Chat Amnesia & Secret Leaks — Writable Obsidian Memory, Deterministic Proof & CoW Sandboxing**

Give your AI assistant persistent Markdown memory you actually own (`< 10 ms` SQLite FTS5 + optional `0 VRAM` CPU Nomic RRF), deterministic anti-hallucination verification (`VRF-<12hex>` proofs against live files), secret/PII firewalls, Copy-on-Write sandboxing, and verified session handoffs — pure Python `3.10+` stdlib, zero `pip` dependencies, zero external telemetry (zero phone-home).

[![Release](https://img.shields.io/badge/Release-r1.1.2%20Public%20Beta-FF3985.svg?labelColor=1E1E24)](https://github.com/Alchemical-3D/Homunculus/releases/latest)
[![PyPI](https://img.shields.io/pypi/v/homunculus-mcp?color=FF3985&labelColor=1E1E24)](https://pypi.org/project/homunculus-mcp/)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/alchemical-3d/homunculus)
[![Dependencies](https://img.shields.io/badge/Pure%20Python%203.10%2B-0%20Deps-595959.svg?labelColor=1E1E24)](docs/Quick_Start_and_Setup_Guide.md)
[![OS Support](https://img.shields.io/badge/OS-Windows%20%7C%20macOS%20%7C%20Linux-595959.svg?labelColor=1E1E24)](docs/Quick_Start_and_Setup_Guide.md)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-808080.svg?labelColor=1E1E24)](LICENSE)
[![Ecosystem](https://img.shields.io/badge/By-Alchemical--3D-C90448.svg?labelColor=1E1E24)](https://github.com/Alchemical-3D)

[**🚀 Quick-Start & Setup**](docs/Quick_Start_and_Setup_Guide.md) &nbsp;•&nbsp; [**🧠 Memory & Obsidian**](docs/Memory_and_Obsidian_Guide.md) &nbsp;•&nbsp; [**🧩 Workflows & Packs**](docs/Workflows_and_Skill_Packs_Guide.md) &nbsp;•&nbsp; [**🧭 Commands & Reference**](docs/Commands_and_Reference_Guide.md) &nbsp;•&nbsp; [**❓ FAQ**](docs/FAQ.md) &nbsp;•&nbsp; [**🏗️ Technical Specs**](ARCHITECTURE.md)

</div>

---

### ⚡ 30-Second Quick Install (`0-GPU`, `0` Dependencies Out of the Box)

**Recommended — Let Your AI Install the Latest Official Release For You:** Clone the latest tagged release (or download the archive from **[GitHub Releases](https://github.com/Alchemical-3D/Homunculus/releases/latest)**), open the folder in your AI editor, and say *"Read [`HOMUNCULUS_START_HERE.md`](HOMUNCULUS_START_HERE.md) and set up Homunculus for my machine."* Your assistant verifies you are on a cut release (`Phase 0`), inspects your OS, Python, editors, and memory folder, previews every change with `--dry-run`, and wires up rules, hooks, and your chosen skill packs safely.

```bash
# Or install the latest official release directly from your terminal (full plugin + rules + hooks + CoreGuard):
git clone --branch r1.1.2 https://github.com/Alchemical-3D/Homunculus.git && cd Homunculus
bash install.sh --client antigravity --packs core   # or: claude | cursor | generic  |  --packs all
# Windows PowerShell: .\install.ps1 -Client antigravity -Packs core
# Standalone MCP stdio server via PyPI: uvx homunculus-mcp
```

*Prefer a no-`git` download? Grab the verified `.tar.gz`/`.zip` archive + `SHA256SUMS.txt` from **[GitHub Releases](https://github.com/Alchemical-3D/Homunculus/releases/latest)**. Preview safely first with `--dry-run` (`-DryRun` on Windows) or remove cleanly anytime with `--uninstall`. Contributors/testers wanting bleeding-edge `main` can omit `--branch r1.1.2`.*

> [!TIP]
> **Not sure which install method, skill pack, memory mode, or search option fits your setup?**
>
> Jump to the **[🚀 Quick-Start & Setup Guide](docs/Quick_Start_and_Setup_Guide.md)**—it keeps the short TL;DR install steps at the top and walks through every AI-guided setup question (including packs, `obsidian` vs. `headless`, and what the optional CPU Nomic embedding model actually does) underneath.

<p align="center">
  <img src="docs/images/homunculus_hero_card.svg" alt="Homunculus — Writable Obsidian Memory, Anti-Hallucination Proof, Sandboxing &amp; Verified Session Handoffs" width="100%" />
</p>

---

## 💡 Why Long-Running AI Engineering Projects Break Down

If you use an AI coding or hardware assistant across weeks or months, you have probably hit the same frustrating wall. Every time you open a fresh chat, the assistant starts with total amnesia, so you end up re-explaining your architecture, hardware tolerances, and past dead-ends over and over.

Keep one giant chat open to avoid that, and a different problem shows up. Context bloats, old discarded ideas start poisoning new answers, and the model quietly guesses a fastener length, pin assignment, or API default instead of checking the real source files.

**Homunculus** fixes that by separating **immutable engineering tooling** from **100% writable Markdown memory**, all under one priority law (`1. Accuracy & Truth > 2. Efficiency > 3. Data Safety > 4. Speed`):

1. **Dynamic Memory You Actually Own (Headless or [Obsidian](https://obsidian.md))**: Every project hub, handoff baton, invariant table, and lesson lives as plain, Git-backed Markdown with zero read-only locks. A disposable local [SQLite FTS5](https://www.sqlite.org/fts5.html) cache gives `< 10 ms` warm keyword recall out of the box, and you can connect an optional **`0 VRAM` CPU embedding server**—such as [Nomic AI](https://www.nomic.ai)'s open-weights [`nomic-embed-text-v1.5`](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF) from [Hugging Face](https://huggingface.co)—anytime for meaning-based hybrid search.
2. **Clean Session Continuity (`session-handoff`: `kickstart` -> `preflight` -> `handoff`)**: Open a fresh, lean chat every day. A manual `handoff` authors a verified (`homunculus_verify`), deep-linked Markdown snapshot under `<memory_root>/Handoffs/<Project>/YYYY-MM-DD_HHMM_<slug>.md` (excluded from FTS5 so it never clogs recall), and `kickstart` resumes from the newest file (or forks from an earlier date) while tracking interim Git and embedded-memory drift.
3. **Stops AI Hallucinations With Proof (`homunculus_verify`)**: Deterministically checks numbers, `[CALC]` dimensional math, and `#L` source citations against real workspace files—issuing cryptographic `VRF-<12hex>` receipts and forcing explicit `[TBD: ...]` markers instead of silent guesswork or invented specs.
4. **Data Safety & Copy-on-Write Sandboxing (`homunculus_audit` + `homunculus_sandbox`)**: Scans staged files and pushes for secrets, PII, and cross-client leaks across `private`, `public`, and `cleanroom` compartments, while testing risky scripts inside isolated Copy-on-Write sandboxes ([Bubblewrap (`bwrap`)](https://github.com/containers/bubblewrap) on Linux, APFS clones on macOS, isolated copies on Windows).

> [!TIP]
> **Zero Lock-In, Zero `pip` Installs, Zero GPU Required**
>
> Homunculus runs on pure Python `3.10+` standard library across **Windows, macOS, and Linux**—no virtual environments, no Docker containers, and no cloud databases. You do not need Obsidian or a local embedding server to start, though both snap right in whenever you want them.

<p align="center">
  <img src="docs/images/diagram_how_homunculus_works.svg" alt="How Homunculus Works — Engine-vs-Data Architecture" width="100%" />
</p>

---

## ⚡ Stock Cloud AI vs. With Homunculus

| Everyday Situation | Stock Cloud AI | With Homunculus (`Release r1.1.2` Public Beta) |
| :--- | :--- | :--- |
| **Starting a Fresh Chat on an Old Project** | Total amnesia—you spend the start of every session re-explaining goals, folder layout, and past bugs. | **`session-handoff` (`kickstart`)** hydrates your latest (or forked) dated handoff, surfaces interim Git/memory drift, and opens with a targeted Restart Q&A before acting on stale assumptions. |
| **Editing a Fragile Subsystem** | Quietly re-introduces a subtle bug or breaks a hard-won invariant you solved last month. | **`preflight`** checks `target_file` before edits and surfaces file-bound `[TRAP]` and `[DEAD-END]` warnings. |
| **Searching Old Notes With Different Words** | Misses a lesson written three months ago unless you remember the exact phrase you typed. | Pure **FTS5** nails exact IDs/symbols (`< 10 ms`), and optional **`0 VRAM` CPU Nomic** catches meaning-based matches via RRF. |
| **Outdated Notes Poisoning New Decisions** | Stale docs sit in chat history or flat folders and quietly steer the AI toward obsolete designs. | **3-State Gravity** (`pinned` / `active` / `archived`) lets you archive or edit any Markdown file in Obsidian—FTS5 syncs in `< 5 ms`. |
| **Writing Technical Docs, BOMs & Specs** | Smoothly invents plausible numbers, torque values, or file links when a source is missing. | **`homunculus_verify`** proves every literal, `[CALC]` equation, and `#L` anchor against live sources (`VRF-<12hex>`) or flags `[TBD]`. |
| **Pushing Code Across Private & Public Repos** | One forgotten `.env` key, customer name, or local workstation path leaks into a public commit. | **`homunculus_audit`** scans UTF-8/16/32 and ZIP docs (`.xlsx`/`.docx`/`.3mf`) at commit and push, enforcing entity walls. |
| **Testing Risky Scripts or Validators** | Runs directly against your live workspace where a bad path can mutate real project files. | **`homunculus_sandbox`** validates inside a Copy-on-Write sandbox (`bwrap`/APFS/copy) with zero host mutations. |

---

## 🧠 Dynamic Memory: Pure FTS5 vs. Optional CPU Nomic Embeddings

Most AI memory tools force an annoying trade-off: either lock your notes inside an opaque cloud database you cannot edit, or dump flat Markdown files into a folder until the AI can no longer find what matters. Homunculus keeps every note as **100% writable Markdown** and layers a fast local search engine on top.

Out of the box, Homunculus builds a disposable [SQLite FTS5](https://www.sqlite.org/fts5.html) index (`.cache/memory_fts.db`) that answers exact keyword, filename, and lesson-ID lookups in under `10 ms` with zero background services. When you want your assistant to connect *meaning* across different wording—like linking *"why did the X-axis stall on reversal?"* to a 3-month-old note titled *"linear rail burr causes carriage hang"*—you can point `.homunculus.json` at any local OpenAI-compatible `/v1/embeddings` server (we test with [Nomic AI](https://www.nomic.ai)'s [`nomic-embed-text-v1.5`](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF) running on CPU at `0 VRAM` via [`llama.cpp`](https://github.com/ggml-org/llama.cpp)) and let **Reciprocal Rank Fusion (RRF)** combine both rankings automatically.

<p align="center">
  <img src="docs/images/diagram_memory_fts5_vs_nomic.svg" alt="Homunculus Memory System — Pure FTS5 vs FTS5 + Nomic Embed v1.5" width="100%" />
</p>

And if you turn that CPU service off (or unplug a laptop), Homunculus tests the single query first and falls back silently to pure FTS5 with zero hangs or errors.

---

## 🕸️ Obsidian Neural Knowledge Graph (Connected, Writable & Isolated)

Because every Homunculus memory file is standard Markdown with clean `[[wikilinks]]` and YAML frontmatter, opening `<memory_root>/` in **[Obsidian](https://obsidian.md)** gives you a living neural network of your engineering brain—Hubs, Hardware/Software Telemetry, Pinned Traps, Playbooks, Standards, and promoted cleanroom Principles—all visually wired together.

Even better, you can run multiple completely separate organizations or client projects inside one vault without worrying about cross-talk. Every project declares an `entity:` scope, so SQL entity isolation walls off separate clients while still letting you share cleanroom `Principles/` and your global `Decision_Profile.md`.

<p align="center">
  <img src="docs/images/diagram_obsidian_neural_graph.svg" alt="Obsidian Neural Knowledge Graph — Connected, Writable & Isolated" width="100%" />
</p>

Explore the complete walkthrough, FTS5 vs. Nomic setup, 3-state gravity rules, and `kickstart` / `handoff` loop in **[🧠 Memory & Obsidian Guide](docs/Memory_and_Obsidian_Guide.md)**.

---

## 🧩 Engineering Workflows, Modular Packs & Standalone Coexistence

Homunculus ships with **8 always-ready Core workflows** (`--packs core`, including `session-handoff` and `/problem-solve`) plus **4 optional drop-in packs** (`studio`, `hardware`, `learning`, `voice`) so you only install the domain tools you actually use.

<p align="center">
  <img src="docs/images/diagram_workflows_and_packs.svg" alt="Day-to-Day Engineering Workflows & Modular Skill Packs" width="100%" />
</p>

> [!NOTE]
> **100% Standalone — Pairs Cleanly With [Apprentice](https://github.com/Alchemical-3D/Apprentice)**
>
> Homunculus requires no other plugins and uses its own isolated namespaces (`homunculus-guard` hook, `homunculus` MCP server, `plugins/homunculus/rules/AGENTS.md`). If you also run **[⚙️ Apprentice](https://github.com/Alchemical-3D/Apprentice)** (our open-source local sidecar for shrinking cloud AI quota burn and offloading grunt work to CPU/local GPU), the two run cleanly side-by-side:
>
> | Role in Your Stack | 🧬 Homunculus (`r1.1.2`) | ⚙️ Apprentice (`r1.2.0`) |
> | :--- | :--- | :--- |
> | **Primary Job** | Project memory, session handoffs, fact-checking (`VRF`), data safety & CoW sandboxing. | Shrinking cloud token burn (`0-GPU` + optional local GPU reads, diff reviews & starter drafts). |
> | **Needs a GPU?** | **No** (`0 VRAM` pure Python + optional CPU Nomic embeddings). | **No** (`0-GPU` on Turn 1; scales up automatically if you have a local GPU). |
> | **Can Run Alone?** | **Yes (100% standalone)** | **Yes (100% standalone)** |

---

## 👥 Built for Both Solo Builders & Engineering Teams

### 🌱 Getting Started Without Overhead
Skip databases, cloud accounts, and Python virtual environments. Homunculus runs on Python `3.10+` stdlib with zero `pip` installs, deploys safely through an AI-guided setup (`HOMUNCULUS_START_HERE.md`) or direct terminal scripts, and protects its installed runtime with read-only `0444` CoreGuard while leaving your memory folder `100%` yours to edit.

### 🛠️ Power Users, Hardware Makers & Multi-Client Teams
Whether you maintain 3D printer CAD assemblies, [Klipper](https://www.klipper3d.org) firmware configs, or multi-repo software systems, Homunculus scales cleanly across **Antigravity**, **[Claude Code](https://claude.ai)**, **[Cursor](https://www.cursor.com)**, and **generic [MCP](https://modelcontextprotocol.io)** on **Windows, macOS, and Linux**. Strict compartment policies (`private`, `public`, `cleanroom`), live `pre-commit`/`pre-push` boundary hooks, and pure-stdlib STEP/STL CAD inspection keep private client work isolated and public releases verified.

---

## 📚 Documentation Index

| Guide | What's Inside |
| :--- | :--- |
| **[1. Quick-Start & Setup Guide](docs/Quick_Start_and_Setup_Guide.md)** | TL;DR install steps across Windows/macOS/Linux (AI-guided via [`HOMUNCULUS_START_HERE.md`](HOMUNCULUS_START_HERE.md), terminal scripts, or `uvx`) plus a full walkthrough of every setup question, skill packs, Obsidian vs. headless memory, CPU Nomic embeddings, and clean uninstall. |
| **[2. Memory, Nomic & Obsidian Guide](docs/Memory_and_Obsidian_Guide.md)** | Plain-English glossary, Pure FTS5 vs. Nomic Embed v1.5 hybrid search, 3-state gravity (`pinned`/`active`/`archived`), the `kickstart` -> `preflight` -> `handoff` loop, and Obsidian neural graph setup. |
| **[3. Workflows, Skill Packs & Data Safety Guide](docs/Workflows_and_Skill_Packs_Guide.md)** | Day-to-day breakdown of the 8 Core workflows (including `session-handoff` & `/problem-solve`) and 4 Optional Packs (`studio`, `hardware`, `learning`, `voice`), multi-compartment firewall, portability audits, and Git hooks. |
| **[4. Commands, Tools & Interaction Reference](docs/Commands_and_Reference_Guide.md)** | Complete directory of every chat slash command, manual workflow trigger (including wrap-up `working_ledger.md` lesson harvest), all `4` MCP tools & actions, 1:1 CLI subcommands, installer flags, pack scripts, hooks, and exactly what each reads or writes. |
| **[5. FAQ](docs/FAQ.md)** | Direct answers on Obsidian, GPU/VRAM requirements, FTS5 vs. Nomic, pairing with Apprentice, CoreGuard read-only protection, privacy, and troubleshooting. |
| **[6. Architecture & Technical Specs *(Tech Spec)*](ARCHITECTURE.md)** | Engine-vs-Data layers, CoreGuard boundary, `4-tool` MCP = 1:1 CLI parity, prompt budget (`3,364 B`), and full Python module map. |
| **[7. AI-Guided Update Guide (`HOMUNCULUS_UPDATE.md`)](HOMUNCULUS_UPDATE.md)** | 4-wave, compaction-safe AI-guided upgrade workflow (`--inspect`, `--sync-installed`, rollback anchors, legacy `v0.3.x` migration path, and [`CHANGELOG.md`](CHANGELOG.md)). |

---

## 📦 How to Get Homunculus & Join the Community

Free and open-source under **Apache License 2.0** ([`LICENSE`](LICENSE))—zero subscriptions, zero external telemetry (zero phone-home), and full personal and commercial rights.

> [!NOTE]
> **Public Beta (`Release r1.1.2`)**
>
> Core Engine-vs-Data separation (`CoreGuard` `0444`), writable Markdown + SQLite FTS5 memory, optional `0 VRAM` CPU Nomic Embed v1.5 RRF hybrid search, dedicated `session-handoff` Two-Phase Kickstart + dated `Handoffs/` vault, `/problem-solve` parallel CoW empirical debugging, `4-tool` stdio MCP server (`homunculus_memory`, `homunculus_verify`, `homunculus_audit`, `homunculus_sandbox`), cross-client installer (`--inspect`, `--sync-installed`, `--dry-run`, `--uninstall`), and all `4` optional skill packs are verified across our offline test suite (`133` unit tests + portability & boundary gates).

- **🚀 Install & Setup**: Homunculus supports **AI-guided interactive setup** (recommended—your AI checks your OS, Python, editors, and memory setup before previewing changes with `--dry-run`) as well as **direct terminal installers** across **Windows, macOS, and Linux**. See the **[🚀 Quick-Start & Setup Guide](docs/Quick_Start_and_Setup_Guide.md)** for full instructions.
- **💬 Community & Setup Help**: Join the [**Alchemical-3D Discord**](https://discord.gg/aE49DW2xXe) to ask setup questions, share Obsidian vault layouts, or suggest new skill packs.
- **🐛 Feedback & Issues**: Open a ticket anytime on the [**GitHub Issue Tracker**](https://github.com/Alchemical-3D/Homunculus/issues).
- **🔗 Ecosystem**: Pairs cleanly with **[⚙️ Apprentice](https://github.com/Alchemical-3D/Apprentice)** — explore all of our open-source hardware, 3D printing, and AI projects at **[🧪 Alchemical-3D](https://github.com/Alchemical-3D)**.

---

## 🙏 Third-Party Tools, Models & Acknowledgements

Homunculus is built on pure Python `3.10+` standard library and integrates cleanly with several outstanding independent open-source projects, standards, and open-weights models. None of these third-party tools are owned by Alchemical-3D—please visit their official websites and repositories to support their work and download optional models or runtimes:

| Project / Resource | Official Link | Role With Homunculus |
| :--- | :--- | :--- |
| **Nomic AI (`nomic-embed-text-v1.5`)** | [nomic.ai](https://www.nomic.ai) • [GitHub](https://github.com/nomic-ai) • [HF Model Card](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5) | Optional third-party open-weights (`Apache-2.0`) embedding model tested for `0 VRAM` CPU hybrid memory recall (any other local `/v1/embeddings` model works too). |
| **Hugging Face** | [huggingface.co](https://huggingface.co) • [Nomic GGUF Weights](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF) | Open model hub for browsing and downloading GGUF embedding models locally. |
| **`llama.cpp` (`llama-server`)** | [github.com/ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) | Optional open-source (`MIT`) local C++ inference & `/v1/embeddings` server. |
| **LM Studio & Ollama** | [lmstudio.ai](https://lmstudio.ai) • [ollama.com](https://ollama.com) | Optional local model hosts supporting OpenAI-compatible `/v1/embeddings`. |
| **Obsidian** | [obsidian.md](https://obsidian.md) | Optional Markdown knowledge-graph application for visually browsing and editing `<memory_root>/`. |
| **SQLite FTS5** | [sqlite.org/fts5.html](https://www.sqlite.org/fts5.html) | Public-domain full-text search engine powering `.cache/memory_fts.db` through Python's built-in `sqlite3`. |
| **Bubblewrap (`bwrap`)** | [github.com/containers/bubblewrap](https://github.com/containers/bubblewrap) | Unprivileged Linux namespace sandboxing engine used as Tier 1 isolation inside `homunculus_sandbox`. |
| **Model Context Protocol (MCP)** | [modelcontextprotocol.io](https://modelcontextprotocol.io) | Open JSON-RPC protocol enabling Homunculus's `4-tool` stdio server across compatible AI editors. |
| **Pillow (`PIL`)** | [python-pillow.org](https://python-pillow.org) | Optional lazy-loaded imaging library used only when rendering new `#FFFFFF` showcase PNG cards in the `studio` pack. |

*All third-party names, models, and trademarks (including Nomic Embed, Hugging Face, Obsidian, `llama.cpp`, LM Studio, Ollama, Bubblewrap, Antigravity, Claude Code, and Cursor) belong to their respective owners. Homunculus is an independent open-source project and is not affiliated with or endorsed by these projects.*

---

## 🤝 Workspace Deployment Consulting & Team Workshops

Need hands-on help setting up structured AI engineering memory, Obsidian vaults, multi-client privacy walls, or hybrid local + cloud workflows across your team? We offer **1-on-1 setup consulting, custom workflow engineering, and interactive workshops** covering both **Homunculus** and **[Apprentice](https://github.com/Alchemical-3D/Apprentice)**:

- **Vault & Memory Architecture**: Designing clean entity-isolated Obsidian vaults, subsystem invariants, and `0 VRAM` CPU Nomic embedding services across Windows, macOS, and Linux.
- **Verification & Data Safety Pipelines**: Configuring `homunculus_verify`, `homunculus_safety.json` compartment walls, and Copy-on-Write sandboxes for software and hardware teams.
- **Live Team Workshops**: Practical sessions showing engineers how to combine persistent memory, deterministic verification, and local sidecars for faster, more trustworthy AI sessions.

> 🤝 **Book Consulting or a Workshop**
>
> Reach out at **[we@alchemical3d.net](mailto:we@alchemical3d.net)** or message us in the **[Alchemical-3D Discord](https://discord.gg/aE49DW2xXe)**.

***

> ☕ **Support Open-Source Development on Ko-fi**
>
> Homunculus is free and open-source with zero cost to entry. If it has saved your team from repeating an old bug, caught a secret leak before push, or brought order to your engineering notes, consider [leaving a tip on Ko-fi](https://ko-fi.com/alchemical3d)!
>
> [![Ko-Fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/alchemical3d)

***

<div align="center">

<img src="https://raw.githubusercontent.com/Alchemical-3D/Brand/main/assets/svg/Alchemical-3D-Badge-Gradient-PRIMARY-Alchemical-3D-Logo-Gradient-PRIMARY-Transparent-Background.svg" alt="Alchemical-3D Banner" width="38%" />

*"Transmuting ideas into reality, layer by layer."*

*Documentation prepared with AI editorial assistance • Engineered & maintained by [Alchemical-3D](https://github.com/Alchemical-3D).*

</div>

<!-- mcp-name: io.github.Alchemical-3D/homunculus -->
