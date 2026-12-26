# ❓ Homunculus FAQ (`r2.1.1`)

**Direct Answers on Verification, Sandboxing, Obsidian Memory, Nomic Embeddings, CoreGuard & Privacy**

---

## 1. General & Setup

### Q1.1: What does Homunculus do in one sentence?
Homunculus gives coding agents **cryptographic claim verification (`VRF-<12hex>`)**, **isolated `bwrap+cow` sandboxing (`0` host mutations)**, **secret/entity boundary auditing**, and an **Obsidian-native v2 Markdown memory vault**—all in pure Python `3.10+` stdlib with zero external telemetry.

### Q1.2: Do I need a GPU, Docker, or `pip install`?
No. Homunculus runs on pure Python `3.10+` stdlib with zero pip dependencies and `0 VRAM`. On Linux, `bwrap` (`bubblewrap`) enables fast `bwrap+cow` sandboxing (with an isolated directory-copy fallback where unavailable).

### Q1.3: Which AI harnesses does `r2.1.1` support?
`r2.1.1` is **Pi-first** (`clients/pi/`, default `--client pi`, Tier-1 live-verified on Linux). **Antigravity** (`--client antigravity`) is live-verified on Linux (`MCP` + hooks + zero-frontmatter `AGENTS.md`), and **Cursor** (`--client cursor`) and **Generic** (`--client generic`) ship deterministic installer, hook, and MCP layouts verified by automated unit tests and 7-cell Cross-OS CI (`Linux`, `macOS`, `Windows`). Standalone `stdio` MCP (`uvx homunculus-mcp`) and the `python3 -B -m homunculus` CLI work anywhere Python `3.10+` is installed.

---

## 2. Memory, Obsidian & Embeddings

### Q2.1: Do I have to use Obsidian?
No. Your v2 memory vault (`projects/<p>/_project.md`, `memories/`, `handoffs/`) is plain Markdown and YAML frontmatter. It works identically with any text editor or Git workflow, and opens natively in [Obsidian](https://obsidian.md) if you want a visual `[[wikilink]]` graph.

### Q2.2: How do Nomic embeddings and SQLite FTS5 work together?
- **Primary: Local `0 VRAM` CPU Nomic + FTS5 RRF (`enabled = True`):** Connects to `http://127.0.0.1:8085/v1/embeddings` (`text-embedding-nomic-embed-text-v1.5`, CPU-only `-ngl 0`, `0 MB` GPU VRAM) for hybrid recall and live up-front reconsolidation (`>= 0.80` advisory / `>= 0.86` conflict gate).
- **Automatic Fallback: Pure SQLite FTS5 (`fts5_fallback`):** If the local embedding server is offline or `HOMUNCULUS_EMBED_ENABLED=0`, Homunculus falls back cleanly to `< 10 ms` pure SQLite FTS5 with zero errors.

### Q2.3: Should I commit `.cache/index.db` to Git?
No. `.cache/index.db` is a disposable local Nomic vector + SQLite FTS5 index. Add `.cache/` to `.gitignore` and rebuild anytime with `python3 -B -m homunculus memory rebuild-index`.

### Q2.4: How does `unpinned_active_count` prevent wasted tool calls?
When Turn-1 `kickstart` hydrates `projects/<p>/_project.md` and the latest handoff, it reports `unpinned_active_count`. If that count is `0`, there are no unpinned active memories to search, so the agent skips redundant Turn-1 `recall` calls automatically.

---

## 3. CoreGuard, Privacy & Telemetry

### Q3.1: Why is the installed Homunculus runtime locked read-only (`0444`)?
**CoreGuard** prevents a coding agent from modifying its own installed rules, hooks, or verifier mid-session. Your writable memory vault (`<memory_root>/`) is **never** locked read-only. To update the runtime, edit or pull the source repo and run `scripts/install.py --upgrade`.

### Q3.2: Does Homunculus send any data to external servers?
**No.** Homunculus has zero external telemetry, zero analytics, and zero cloud sync. All verification, sandboxing, auditing, and FTS5 indexing run `100%` locally (with local loopback-only requests to `HOMUNCULUS_EMBED_URL` unless `HOMUNCULUS_EMBED_ENABLED=0`).

### Q3.3: Can I isolate multiple clients or private repos in one vault?
Yes. Tag each project's `_project.md` and notes with `entity:` and `compartment:` (`private`, `public`, `cleanroom`). Both `homunculus_memory` and `homunculus_audit` enforce those boundaries locally.

---

## 4. Updates & Troubleshooting

### Q4.1: How do I upgrade safely without touching my memory vault?
Run `python3 -B scripts/install.py --client pi --packs <your_packs> --memory-root <path> --upgrade` (or `--sync-installed`), then confirm `--inspect` reports `in_sync=True`. See [HOMUNCULUS_UPDATE.md](../HOMUNCULUS_UPDATE.md).

### Q4.2: `homunculus_verify` fails on a doc I edited — why?
`homunculus_verify` fails closed when a relative link is broken, a `[CALC]` expression disagrees with its inputs, or a cited `#L` line range / JSON key-suffix metric does not match the live workspace source. Fix the drift or mark genuine unknowns with explicit `TBD` placeholders and re-run.
