<div align="center">

# 🧠 Homunculus Memory, Nomic Embeddings & Obsidian Guide

**How Dynamic Writable Memory Works in Plain English — Pure FTS5 vs. CPU Nomic Hybrid Search, Session Handoffs & the Obsidian Neural Graph**

[**🏠 Main Landing Page**](../README.md) &nbsp;•&nbsp; [**🚀 Quick-Start Guide**](Quick_Start_and_Setup_Guide.md) &nbsp;•&nbsp; [**🧩 Workflows & Packs**](Workflows_and_Skill_Packs_Guide.md) &nbsp;•&nbsp; [**🧭 Commands & Reference**](Commands_and_Reference_Guide.md) &nbsp;•&nbsp; [**❓ FAQ**](FAQ.md) &nbsp;•&nbsp; [**🏗️ Technical Specs**](../ARCHITECTURE.md)

</div>

---

## 1. Quick Glossary (Before the Diagrams)

If you do not live inside search-engine plumbing every day, a few terms below show up throughout Homunculus. Here is what they mean in plain English:

- **[SQLite FTS5](https://www.sqlite.org/fts5.html)**: Built-in full-text search inside Python's standard SQLite library. Think of it like a lightning-fast back-of-the-book index (`< 10 ms`) that finds exact words, filenames, and IDs with zero extra software.
- **Embeddings / [Nomic Embed v1.5](https://www.nomic.ai)**: An optional third-party open-weights (`Apache-2.0`) model by [Nomic AI](https://github.com/nomic-ai) (available on [Hugging Face](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF), `~200 MB` RAM on CPU, **`0 VRAM`**) that turns sentences into number vectors based on *meaning* rather than exact spelling—so *"X-axis stall"* lands right next to *"linear rail carriage hang"*. Any other local OpenAI-compatible `/v1/embeddings` model works too.
- **RRF (Reciprocal Rank Fusion)**: A simple, battle-tested formula (`1 / (k + rank)`) that blends the FTS5 exact-word shortlist and the Nomic meaning shortlist into one ranked list so you get the best of both worlds.
- **3-State Gravity (`pinned` / `active` / `archived`)**: How Homunculus decides which notes deserve priority in your AI's limited context window, and how it stops outdated notes from poisoning future answers.
- **Entity Isolation**: A hard SQL wall based on the `entity:` tag in each project's frontmatter, making sure memories from Company A or Client A never leak into Company B's chats.

---

## 2. Pure FTS5 vs. FTS5 + Nomic Embed v1.5 (Plain-English Walkthrough)

Every Homunculus memory note lives as a normal Markdown (`.md`) file in `<memory_root>/`. Whenever you edit, add, or archive a note (in your editor, in Obsidian, or through your AI), Homunculus refreshes a disposable SQLite index at `.cache/memory_fts.db` automatically in under `5 ms`.

That leaves one simple question: **what changes when you turn on the optional Nomic Embed v1.5 service?**

Picture a real workshop or software scenario. Three months ago, you solved a tricky mechanical snag and logged it as:
> **`LL-07 [TRAP]: Linear rail burr causes carriage hang under belt tension`**

Today, you open a fresh chat and ask using completely different everyday words:
> *"Why did the X-axis stall whenever the toolhead changed direction?"*

<p align="center">
  <img src="images/diagram_memory_fts5_vs_nomic.svg" alt="Homunculus Memory System — Pure FTS5 Keywords vs FTS5 + Nomic Embed v1.5" width="100%" />
</p>

### Without Nomic (Pure SQLite FTS5 — Default Out of the Box)
- **What happens**: FTS5 splits your query into stemmed words (`axis`, `stall`, `toolhead`, `direction`) and compares them against the saved note (`rail`, `burr`, `carriage`, `hang`, `tension`). Because those two sentences share **zero literal words**, keyword search alone can miss `LL-07` even though both describe the exact same physical problem.
- **Where Pure FTS5 shines**: Exact lesson IDs (`LL-07`, `PB-02`), filenames (`power_ctrl.py`), part numbers (`M3x8 SHCS`), error codes, and `pinned` Subsystem Invariants hit immediately in `< 10 ms` with **zero background servers and zero extra RAM**.

### With Nomic Embed v1.5 (`0 VRAM` CPU Service — Opt-In Hybrid RRF)
- **What happens**: Homunculus runs **both** engines in parallel:
  1. **Track 1 (FTS5 BM25)** grabs exact symbol, ID, and filename hits using column weights (`Title 2.5x`, `Files 2.0x`, `Scope 1.5x`, `Body 1.0x`).
  2. **Track 2 (Local Nomic CPU)** tags your query with `search_query:` and your notes with `search_document:` (Nomic's asymmetric task prefixes), compares meaning vectors via cosine similarity, and strips weak background matches using an **adaptive cosine floor** (`max(0.25, median + 0.35 * spread)`).
  3. **Reciprocal Rank Fusion (RRF)** combines both shortlists and applies engineering gravity (`pinned 1.5x`, `TRAP 1.25x`, `DEAD-END 1.15x`, `TRADE-OFF 1.05x`, `WIN 1.00x`).
- **The result**: *"X-axis stall on direction change"* immediately pulls up `LL-07: Linear rail burr causes carriage hang` at `#1`—while exact ID and filename searches stay just as fast and accurate as Pure FTS5.
- **Zero-risk offline fallback**: Before syncing chunks, Homunculus tests the single query first. If you stop the CPU Nomic service, unplug a laptop, or switch machines, it drops silently back to Pure FTS5 without hanging or throwing errors.

---

## 3. 3-State Gravity: Stopping Stale Notes From Poisoning Your AI

Old engineering notes are valuable as history, though they become dangerous when an AI treats last year's discarded prototype as today's active rule. Homunculus solves that with **3-State Gravity**:

| State | Recall Weight | Everyday Role | How You Change It |
| :--- | :---: | :--- | :--- |
| **`pinned`** | **`1.50x`** *(always surfaced)* | Hard-won Subsystem Invariants (`Chesterton's Fence`), critical safety laws, and `Profile/Decision_Profile.md`. | Tag `status: pinned` or add a row to `SUBSYSTEM-INVARIANTS`. |
| **`active`** | **`1.00x`** *(archetype-weighted)* | Live lessons (`TRAP 1.25x`, `DEAD-END 1.15x`, `TRADE-OFF 1.05x`, `WIN 1.00x`, `NOTE 0.95x`), Playbooks, and Telemetry. | Default state for new lessons via `homunculus_memory(action="add")`. |
| **`archived`** | **`0.0x` default** (`0.85x` opt-in) | Superseded prototypes, retired architectures, or noisy traps you no longer want steering daily chats. | Call `action="set_status"` (`status="archived"`) **or** edit/delete the note directly in Obsidian. |

Because `<memory_root>/` has **zero read-only locks**, you never have to run a ceremony or sudo command to fix a misleading note. Edit it in Obsidian, save the file, and `.cache/memory_fts.db` re-indexes your change in `< 5 ms` on the very next tool call.

---

## 4. Setting Up Optional `0 VRAM` CPU Nomic Embeddings

[Nomic Embed v1.5](https://www.nomic.ai) (`nomic-embed-text-v1.5`, `Apache-2.0`) is an independent open-weights embedding model created by **[Nomic AI](https://github.com/nomic-ai)**—not an Alchemical-3D product. Homunculus supports *any* local OpenAI-compatible `/v1/embeddings` model, though we test and recommend `nomic-embed-text-v1.5` because its `Q8_0` GGUF is tiny (`~140 MB`) and runs cleanly on **CPU only** (`-ngl 0`) at roughly `~200 MB` of system RAM and **`0 MB` of GPU VRAM**—leaving 100% of your graphics card free for CAD, games, or a local LLM sidecar like Apprentice.

1. **Download the GGUF model weights from [Hugging Face](https://huggingface.co)**:
   - Official Nomic AI GGUF repository: **[`nomic-ai/nomic-embed-text-v1.5-GGUF`](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF)** *(grab `nomic-embed-text-v1.5.Q8_0.gguf`, or browse [Hugging Face](https://huggingface.co/models?pipeline_tag=feature-extraction) if you prefer another local embedding model)*.
   - Full model card and license details: **[`nomic-ai/nomic-embed-text-v1.5`](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5)**.
2. **Start a local OpenAI-compatible `/v1/embeddings` server on loopback** (for example, [`llama-server`](https://github.com/ggml-org/llama.cpp) on CPU):
   ```bash
   llama-server \
     -m /path/to/nomic-embed-text-v1.5.Q8_0.gguf \
     --embedding \
     --pooling mean \
     -ngl 0 \
     --host 127.0.0.1 \
     --port 8085
   ```
   *([LM Studio](https://lmstudio.ai) on `:1234` and [Ollama](https://ollama.com) on `:11434` also work if you prefer them—just point `endpoint` to their `/v1/embeddings` URL.)*
3. **Enable it in your workspace `.homunculus.json`**:
   ```json
   {
     "schema_version": "2.0.0",
     "memory_mode": "obsidian",
     "memory_dir": "memory",
     "embeddings": {
       "enabled": true,
       "endpoint": "http://127.0.0.1:8085/v1/embeddings",
       "model": "nomic-embed-text-v1.5"
     }
   }
   ```
4. **Verify**: Run `python3 -B -m homunculus status`—you will see `FTS5+embed` active. On the next `kickstart` or `recall`, Homunculus embeds only new or edited chunks and caches the vectors inside `.cache/memory_fts.db`.

---

## 5. How `kickstart`, `preflight` & `handoff` Power Long-Running Projects

Short tasks are easy for any AI. Multi-week and multi-month engineering projects are where stock chat windows fall apart, since you either suffer total amnesia in every new chat or drag a bloated, drifting mega-chat along for weeks.

Homunculus replaces mega-chats with a crisp **5-stage continuity loop** so you can open a **fresh, fast chat every day** and pick up right where you left off—even three months later:

<p align="center">
  <img src="images/diagram_kickstart_handoff_loop.svg" alt="The Kickstart -> Preflight -> Handoff Loop for Long-Running Projects" width="100%" />
</p>

1. **`kickstart` (Turn 1 — `session-handoff` Two-Phase Protocol)**:
   - **Phase A (Deep Hydration):** Loads your **most recent dated Markdown handoff** from `<memory_root>/Handoffs/<Project>/` (or an earlier file if you pass `handoff_file=...` to fork/rewind), consumes its `Deep Context to Re-Read` shortlist and open tasks, reconciles **interim changes** (Git commits & dirty files since the handoff SHA, new lessons added after the handoff date, archived/renamed embedded memory anchors, and modified/missing referenced files), and surfaces the complete `pinned_index` manifest (keeping `AUTO-TREE` on disk in `<Project>.md` so Turn-1 context stays lean).
   - **Phase B (Restart Q&A Gate):** Rather than assuming the old `Next Steps` still apply, presents a concise Kickstart Alignment Brief and prompts you with **2–5 targeted Restart Q&A questions** to clear up drift, conflicts, open `[TBD]`s, new external info, and today's direction before editing begins.
2. **`preflight` (Right Before Editing a Key File)**: Pass `target_file="src/module.py"` before changing a critical module. Homunculus surfaces file-bound `[TRAP]` and `[DEAD-END]` guardrails (`Chesterton's Fence`) so your AI doesn't accidentally delete a load-bearing fix you made six weeks ago.
3. **Build, Test & Verify**: Work in a clean, fast chat. Run `homunculus_verify` before shipping specs or docs, and `homunculus_sandbox` before running risky scripts.
4. **Capture & Curate (`add` / `set_status`)**: When you hit a sneaky trap, dead-end, or trade-off, log it once with `action="add"`. When an old rule becomes obsolete, archive it (`0.0x` weight) so memory stays sharp.
5. **`handoff` + `homunculus_verify` + Opt-In Lesson Harvest (Manual Session Wrap-Up — `session-handoff` skill)**: When you are ready to wrap up a session or milestone, ask your AI to create a handoff (intentionally **manual / user-triggered**, not automated by background hooks). The `session-handoff` skill folds any manual marathon-session `scratch/working_ledger.md` notes into a context-rich, deep-linked Markdown snapshot (`YYYY-MM-DD_HHMM_<slug>.md`) inside `<memory_root>/Handoffs/<Project>/` (Git-tracked with your vault, excluded from FTS5/Nomic recall so old handoffs never pollute search), embeds active memory anchors (`LL-*`, `INV:*`, `PRIN-*`) for future drift tracking, updates the hub pointer + frontmatter `repo_head_sha`, verifies the handoff via `homunculus_verify`, and proposes `1–3` candidate durable lessons for your explicit approval before calling `action="add"`. Close the chat—tomorrow's fresh chat picks up cleanly in seconds (or can fork from any earlier dated handoff via `list_handoffs`). See the **[🧭 Commands & Reference Guide](Commands_and_Reference_Guide.md)** for every action, flag, and hook interaction.

> [!TIP]
> **When to Use `scratch/working_ledger.md` (Marathon Sessions Only)**
>
> Skip `scratch/working_ledger.md` during normal or single-compaction chats — native compaction and manual end-of-session handoffs already handle them cleanly with zero extra token overhead. Reserve a manual `<= 3 KB` `scratch/working_ledger.md` note strictly for **marathon multi-compaction sessions** where exact file/line anchors or dead-ends need to survive `2–3+` compactions inside one thread.

---

## 6. The Obsidian Neural Knowledge Graph (Connected, Writable & Isolated)

Because Homunculus writes clean Markdown files with standard `[[wikilinks]]` and YAML frontmatter, opening `<memory_root>/` as an **[Obsidian](https://obsidian.md) Vault** turns your engineering memory into an interactive neural graph you can explore visually at any time.

<p align="center">
  <img src="images/diagram_obsidian_neural_graph.svg" alt="Obsidian Neural Knowledge Graph — Connected, Writable & Isolated" width="100%" />
</p>

### How Every Node Plays Its Role
- **Project Hub (`Projects/<Project>/<Project>.md`)**: The glowing center of each project cluster, linking out to Telemetry, Lessons, Playbooks, Tasks, and Standards while holding your live `AUTO-TREE` and latest `SESSION-HANDOFF` pointer to `Handoffs/<Project>/`.
- **Telemetry (`_Software.md` / `_Hardware.md`)**: Ground-truth module maps, CAD bounding boxes, pinouts, and verified specs that `homunculus_verify` checks against.
- **Lessons Learned & Invariants (`_Lessons_Learned.md`)**: `pinned` Traps glow brightest (`1.5x`), `active` Trade-offs and Wins orbit nearby, and `archived` notes dim to `0.0x` recall while staying readable for historical reference.
- **Shared Cleanroom Shelf (`Profile/` + `Principles/`)**: General engineering laws promoted via `promote_principle` (automatically stripped of project names and local user paths) so lessons learned on one project help *every* project without leaking secrets.
- **Quarantine (`Projects/<Project>/Quarantine/`)**: A dashed holding zone for raw brainstorms, web clippings, and unverified notes (`[QUARANTINED — DO NOT CITE AS FACT]`)—visible to you in Obsidian, ignored by `homunculus_verify`.
- **SQL Entity Isolation Wall**: Distinct `entity:` scopes (for example, your personal open-source org vs. a private consulting client) live safely inside the same vault with **zero cross-linking or cross-entity recall**.

> [!TIP]
> **Vault Sync & `.cache/` Tip**
>
> `.cache/memory_fts.db` is strictly disposable—exclude `.cache/` in `.gitignore` and in any file-sync tool (such as Obsidian Sync). Whenever you sync your Markdown vault onto another workstation or laptop, Homunculus rebuilds `.cache/memory_fts.db` automatically on the first call.

***
*Documentation prepared with AI editorial assistance • Engineered & maintained by [Alchemical-3D](https://github.com/Alchemical-3D).*
