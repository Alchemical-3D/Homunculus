<div align="center">

# ❓ Homunculus FAQ

**Direct Answers on What Homunculus Does, Obsidian, Nomic Embeddings, Pairing With Apprentice, CoreGuard, Privacy & Troubleshooting**

[**🏠 Main Landing Page**](../README.md) &nbsp;•&nbsp; [**🚀 Quick-Start Guide**](Quick_Start_and_Setup_Guide.md) &nbsp;•&nbsp; [**🧠 Memory & Obsidian**](Memory_and_Obsidian_Guide.md) &nbsp;•&nbsp; [**🧩 Workflows & Packs**](Workflows_and_Skill_Packs_Guide.md) &nbsp;•&nbsp; [**🧭 Commands & Reference**](Commands_and_Reference_Guide.md) &nbsp;•&nbsp; [**🔄 Update Guide**](../HOMUNCULUS_UPDATE.md)

</div>

---

## Quick Jump
1. [What Homunculus Does](#1-what-homunculus-does)
2. [Memory, Obsidian & Nomic Embeddings](#2-memory-obsidian--nomic-embeddings)
3. [Pairing With Apprentice & Other Plugins](#3-pairing-with-apprentice--other-plugins)
4. [CoreGuard, Privacy & Entity Isolation](#4-coreguard-privacy--entity-isolation)
5. [Updates & Troubleshooting](#5-updates--troubleshooting)

---

## 1. What Homunculus Does

### Q1.1: What does Homunculus do in one sentence?
**Homunculus gives your AI coding or engineering assistant persistent writable Markdown memory, deterministic fact-checking (`VRF` receipts), secret/PII boundary scanning, and Copy-on-Write sandboxing—all in pure Python `3.10+` stdlib with zero cloud lock-in.**

### Q1.2: Do I need a GPU, Docker, or `pip install` to use it?
**No.** Homunculus uses Python `3.10+`'s built-in standard library (`sqlite3`, `ast`, `json`, `urllib`, `unittest`) with **zero `pip` installs, zero virtual environments, and `0 GB` of VRAM**. Even the optional Nomic Embed v1.5 service runs cleanly on CPU (`~200 MB` RAM, `0 VRAM`).

### Q1.3: Which AI editors and operating systems work with Homunculus?
Homunculus runs on **Windows, macOS, and Linux** and ships native installers for **Antigravity**, **Claude Code**, **Cursor**, and **generic MCP / `AGENTS.md`** clients via `scripts/install.py` (`install.sh` / `install.ps1`).

---

## 2. Memory, Obsidian & Nomic Embeddings

### Q2.1: Do I have to use [Obsidian](https://obsidian.md)?
**No.** Homunculus supports both **`headless`** (plain Git-backed Markdown) and **`obsidian`** modes. [Obsidian](https://obsidian.md) is an independent application and completely optional—opening `<memory_root>/` in Obsidian simply gives you a visual neural graph and convenient note editor over the exact same Markdown files.

### Q2.2: What is the real difference between Pure FTS5 and FTS5 + Nomic Embed v1.5?
- **Pure [SQLite FTS5](https://www.sqlite.org/fts5.html) (default)**: Instant `< 10 ms` keyword, filename, and lesson-ID search with zero background services. If you search for `LL-07`, `homunculus_verify`, or `M3x8`, FTS5 nails it every time.
- **FTS5 + Local CPU Embeddings (opt-in)**: Connects to any local OpenAI-compatible `/v1/embeddings` server (such as [`llama.cpp`](https://github.com/ggml-org/llama.cpp), [LM Studio](https://lmstudio.ai), or [Ollama](https://ollama.com)) running an open-weights model from [Hugging Face](https://huggingface.co)—we test with [Nomic AI](https://www.nomic.ai)'s [`nomic-embed-text-v1.5-GGUF`](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF) (`Apache-2.0`, `0 VRAM` CPU). Meaning-based Reciprocal Rank Fusion (RRF) means asking *"Why did the X-axis stall on direction change?"* still finds a 3-month-old lesson titled *"Linear rail burr causes carriage hang under belt tension"*.
- **Automatic fallback**: If the local CPU embedding endpoint is stopped or unreachable, Homunculus tests the single query first and drops silently back to Pure FTS5 with zero hangs.

### Q2.3: What happens if a memory becomes outdated or starts steering the AI wrong?
**Archive or edit it immediately.** `<memory_root>/` is `100%` writable—there are zero read-only locks on your notes. Either ask your AI to run `homunculus_memory(action="set_status", status="archived")` (which drops default recall weight to `0.0x`), or open the Markdown file in Obsidian/your editor and change or delete it directly. `.cache/memory_fts.db` re-indexes your edit automatically in `< 5 ms`.

### Q2.4: Should I commit `.cache/memory_fts.db` to Git or sync it in Obsidian Sync?
**No.** `.cache/memory_fts.db` is a disposable local cache containing the SQLite FTS5 index and cached vector blobs. Keep `.cache/` ignored—Homunculus rebuilds it automatically on any machine from your plain Markdown files.

### Q2.5: Is session handoff automatic, or do I trigger it myself?
**It is intentionally manual today** via the dedicated **`session-handoff`** core skill—there is no background hook that auto-writes handoffs when a chat closes. When you are ready to wrap up a session or milestone, ask your AI to create a handoff; it authors a context-rich, deep-linked Markdown file under `<memory_root>/Handoffs/<Project>/YYYY-MM-DD_HHMM_<slug>.md` (Git-tracked with your vault, excluded from FTS5/Nomic recall), verifies it with `homunculus_verify`, and updates the hub pointer. On your next chat, `kickstart` hydrates the newest file (or an earlier fork), reconciles interim Git and embedded-memory drift, and prompts a concise **Restart Q&A** to clear up conflicts, open `[TBD]`s, and direction before making assumptions.

### Q2.6: When should I use `scratch/working_ledger.md` before `/compact`?
**For marathon multi-compaction sessions only.** Normal and single-compaction chats do not need it — native client compaction plus a manual end-of-session `session-handoff` already covers them with zero extra token burn. If a single thread spans `2–3+` compactions and you want exact `file#L` anchors, dead-ends, or receipts preserved across summaries, ask your AI right before `/compact` to write a flat `<= 3 KB` `<artifact_dir>/scratch/working_ledger.md`, and Homunculus will automatically point the AI to read it once after compaction (strictly when modified since the prior compaction).

---

## 3. Pairing With Apprentice & Other Plugins

### Q3.1: Do I need Apprentice to use Homunculus (or vice versa)?
**No—both are `100%` standalone.** Neither plugin depends on the other.

### Q3.2: What happens if I run Homunculus and Apprentice together?
They complement each other with **zero hook, rule, or MCP name collisions** (`homunculus-guard` + `homunculus` MCP vs. `apprentice` hook + `apprentice_sidecar` MCP):
- **🧬 Homunculus** handles **project memory, session handoffs, claim/math verification, secret/PII firewalls, and CoW sandboxing**.
- **⚙️ Apprentice** handles **cloud quota reduction, fast `0-GPU` code extraction, local GPU diff reviews, and starter file drafting**.
- Because Homunculus's optional Nomic embedding service runs on **CPU (`0 VRAM`)**, it leaves `100%` of your graphics card VRAM open for Apprentice's local GPU model.

---

## 4. CoreGuard, Privacy & Entity Isolation

### Q4.1: Why is the installed Homunculus runtime locked read-only (`0444`), while memory is writable?
That is **Engine vs. Data Separation**:
- Locking the *installed runtime copy* (`~/.gemini/config/plugins/homunculus`) read-only with `PreToolUse` CoreGuard stops an AI agent from accidentally mutating its own safety hooks, verifier logic, or rules mid-task.
- Leaving your Git checkout and `<memory_root>/` **`100%` writable** guarantees you always own your notes and can edit, reorganize, or archive memories freely without lock ceremonies.

### Q4.2: Can I safely keep multiple companies or private clients in one Obsidian vault?
**Yes.** Every project hub declares an `entity:` and `compartment:` (`private`, `public`, `cleanroom`). SQL recall queries strictly isolate to `(active_entity, 'shared')`, so Client A's lessons never surface during Client B's sessions, while `homunculus_audit` blocks private keywords and secrets from crossing into public commits.

### Q4.3: Does Homunculus send any data to external servers?
**No.** Everything runs strictly locally—pure Python stdlib, local SQLite FTS5, and (only if you opt in) a loopback `127.0.0.1` embedding endpoint. Zero telemetry, zero cloud sync, zero external network calls.

---

## 5. Updates & Troubleshooting

### Q5.1: How do I update Homunculus safely without losing my memory or packs?
Open a fresh chat and ask your AI to follow **[🔄 HOMUNCULUS_UPDATE.md](../HOMUNCULUS_UPDATE.md)**. It runs a 4-wave, compaction-safe workflow (`--inspect`, rollback anchor, `--sync-installed --dry-run`, live sync, and offline test verification) that automatically preserves each client's `--packs` and never touches `<memory_root>/`.

### Q5.2: Common Status Messages & Fixes

| Status / Message | Meaning | Recommended Action |
| :--- | :--- | :--- |
| `HOMUNCULUS=READY (v1.1.2) \| Memory: ... (FTS5)` | Active with Pure SQLite FTS5 (`0` external services). | Normal default state—ready to use immediately. |
| `HOMUNCULUS=READY (v1.1.2) \| Memory: ... (FTS5+embed)` | Active with SQLite FTS5 + local Nomic hybrid RRF search. | Normal hybrid state; falls back to FTS5 automatically if the CPU service stops. |
| `[CoreGuard BLOCK] Read-only installed runtime` | An agent tried to edit installed plugin files or chain a shell command onto `install.py`. | Run upgrades strictly as a **single, unchained** `scripts/install.py` command (see [`HOMUNCULUS_UPDATE.md`](../HOMUNCULUS_UPDATE.md)). |
| `[FAIL] Python 3.10+ required` | System `python3` is older than `3.10` or hit a Windows Store stub. | Install Python `3.10+` or pass `--python /path/to/python3` (`-PythonBin` on Windows). |
| `homunculus_verify: unbacked claims` | A technical doc has a number, math expression, or `#L` citation not found in its verified sources. | Point `--sources` at the authoritative CAD/config/code file, fix the typo, or mark genuinely unknown values inline as `[TBD: <missing_variable>]`. |

---

<div align="center">

**Still have a question?** Ask in the [**Alchemical-3D Discord**](https://discord.gg/aE49DW2xXe) or open an issue on the [**GitHub Issue Tracker**](https://github.com/Alchemical-3D/Homunculus/issues).

</div>

***

> ☕ **Support Open-Source Development on Ko-fi**
>
> Homunculus is free and open-source with zero cost to entry. If it has saved you hours of re-explaining or caught a subtle bug before shipping, consider [leaving a tip on Ko-fi](https://ko-fi.com/alchemical3d)!
>
> [![Ko-Fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/alchemical3d)

***
*Documentation prepared with AI editorial assistance • Engineered & maintained by [Alchemical-3D](https://github.com/Alchemical-3D).*
