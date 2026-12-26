<div align="center">

# 🧬 Homunculus

**Truth, Verification, Isolated Sandboxing & Obsidian-Native Memory for Coding Agents**

[![Release](https://img.shields.io/badge/Release-r2.1.0-FF3985?style=for-the-badge)](https://github.com/Alchemical-3D/Homunculus/releases/tag/r2.1.0)
[![Pi-First](https://img.shields.io/badge/Harness-Pi--First-4DA3FF?style=for-the-badge)](docs/Quick_Start_and_Setup_Guide.md)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B%20Stdlib%20Only-2ECC71?style=for-the-badge)](ARCHITECTURE.md)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache--2.0-F2C258?style=for-the-badge)](LICENSE)

<img src="docs/images/homunculus_hero_card.svg" alt="Homunculus r2.1.0 — Truth, Verification, Isolated Sandboxing &amp; Obsidian-Native Memory for Coding Agents" width="100%" />

</div>

> [!NOTE]
> **Pi-First (`r2.1.0`):** **Pi** (`clients/pi/`) is the primary Tier-1 native harness and default `--client pi` target. Installer layouts for `antigravity`, `cursor`, and `generic` (`MCP` + hooks + `AGENTS.md`) are also supported via `--client`, and the core Python engine (`homunculus/`) and `stdio` MCP server remain harness-agnostic.

---

## What Homunculus Does

Coding agents move fast, but on real engineering repos they suffer from four compounding failures: they forget project invariants every time a chat resets, patch symptoms instead of root causes, invent plausible-sounding specs, and mutate live host files while experimenting. **Homunculus** (`r2.1.0`, pure Python `3.10+` stdlib, zero external telemetry) closes all four gaps with deterministic local tooling:

1. **Remember & Evolve Project Invariants in Real Time (`homunculus_memory`)**
   Most agent memory tools passively dump notes from behind until the vault turns stale and poisonous. Homunculus acts **proactively up front**: Turn-1 `kickstart` hydrates pinned invariants, live git drift, and flags `stale_handoff_refs` so superseded notes are never revived, while file-path preflight (`recall` + `file_path`) surfaces linked traps before risky edits. When saving new lessons, **surprisal-gated reconsolidation** challenges every candidate up front across **primary local `0 VRAM` CPU Nomic embeddings** (with automatic SQLite FTS5 `fts5_fallback` when offline)—flagging overlaps (`>= 0.80` advisory) for in-place `update` and automatically blocking conflicting writes (`>= 0.86` conflict gate) until you atomically `supersede` the outdated rule. Everything lives in plain, writable Obsidian-native Markdown (`projects/<project>/_project.md`, `memories/`, `handoffs/`, plus `global/` workstation notes) with strict `entity:` / `compartment:` isolation.

2. **Solve Hard Bugs Without Breaking the Foundation (`problem-solve`)**
   When leaving a defect breaks the system and a naive patch risks the foundation, Homunculus runs a structured **6-phase, 3-gate empirical loop**: reproduce the defect at its origin, design at least `3` structurally distinct solution angles (root-site fix, class eliminator, structural refactor), evaluate candidate patches in parallel Copy-on-Write sandboxes (`0` live host mutations), synthesize the winning mechanisms, run a second-round hardening verification + deterministic diff audit (blocking swallowed errors, sleeps, and symptom-site shims), and stamp a verified `decision_record.md` (`VRF-<12hex>`).

3. **Stop Hallucinations (`homunculus_verify`)**
   Replace "trust me" prose with deterministic local proof. `homunculus_verify` checks technical specs, `[CALC]` dimensional math, `#L` source citations, relative links, and structured JSON key-suffix metrics directly against workspace files—emitting a cryptographic `VRF-<12hex>` receipt and flagging missing evidence explicitly instead of guessing.

4. **Test Without Breaking Host Files & Guard Data Boundaries (`homunculus_sandbox` & `homunculus_audit`)**
   Run exploratory scripts, candidate patches, and full test suites inside an isolated `bwrap+cow` Copy-on-Write sandbox with **`0` live host mutations**, paired with pre-commit/pre-push secret, PII, and cross-entity boundary scanning (`private`, `public`, `cleanroom`) and a `CoreGuard` read-only runtime (`0444`) that agents cannot silently weaken mid-session.

---

## 3-Command Quick Install (`r2.1.0` — Pi-First)

```bash
# 1. Clone the official r2.1.0 release
git clone --branch r2.1.0 --depth 1 https://github.com/Alchemical-3D/Homunculus.git ~/Homunculus

# 2. Install into Pi with Core + Memory packs (add studio,hardware as needed)
python3 -B ~/Homunculus/scripts/install.py --client pi --packs core,memory --memory-root ~/Engineering/memory-v2

# 3. Verify installation health (read-only runtime + writable memory vault)
python3 -B ~/Homunculus/scripts/install.py --inspect
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus status
```

- **Zero pip dependencies:** Runs strictly on Python `3.10+` stdlib.
- **Read-only runtime (`CoreGuard`):** Installed runtime files are locked read-only; your Markdown memory vault stays `100%` writable and Git-backed.
- **Zero phone-home:** No external analytics, no cloud memory sync, no background daemons.

See the [Quick-Start & Setup Guide](docs/Quick_Start_and_Setup_Guide.md) for optional packs (`studio`, `hardware`), local `0 VRAM` CPU Nomic setup (`127.0.0.1:8085`), and upgrading.

---

## Cumulative Verification Proof

Homunculus is benchmarked independently in **[Alchemical-Benchmarks](https://github.com/Alchemical-3D/Alchemical-Benchmarks)** using whole-suite cumulative totals (zero cherry-picked micro-slices):

| Verification Surface | Cumulative Outcome | Reproducible Proof |
| :--- | :--- | :--- |
| **Pi End-to-End Correctness** | **`100%`** pass rate · **`0`** `PRIN-09` drift across matched Pi E2E runs | [`packs/pi_e2e`](https://github.com/Alchemical-3D/Alchemical-Benchmarks/tree/main/packs/pi_e2e) |
| **Sandbox & Data Safety** | **`0`** live host mutations (`bwrap+cow`) · **`0`** secret or cross-entity leaks | [`packs/pi_e2e`](https://github.com/Alchemical-3D/Alchemical-Benchmarks/tree/main/packs/pi_e2e) |
| **Memory Recall & Isolation** | Primary `0 VRAM` CPU Nomic + FTS5 RRF (`fts5_fallback` offline) · strict `entity:` firewall | [`packs/homunculus_nomic`](https://github.com/Alchemical-3D/Alchemical-Benchmarks/tree/main/packs/homunculus_nomic) |
| **Quota Footprint (Honest Trade-Off)** | **Near-neutral** — Homunculus buys **Truth & Continuity**, not token compression | [`packs/pi_e2e`](https://github.com/Alchemical-3D/Alchemical-Benchmarks/tree/main/packs/pi_e2e) |

Verified locally (`126` unit tests via `python3 -B -m unittest discover -s tests`) running inside `bwrap+cow` isolation.

---

## Documentation Map

| Guide | What You'll Find |
| :--- | :--- |
| **[Quick-Start & Setup](docs/Quick_Start_and_Setup_Guide.md)** | Pi-first `r2.1.0` install, `--packs` selection, memory initialization, and local CPU Nomic setup. |
| **[Memory & Obsidian Vault](docs/Memory_and_Obsidian_Guide.md)** | v2 vault layout (`projects/<p>/_project.md`, `memories/`, `handoffs/`, `global/`), Nomic primary + `fts5_fallback`, reconsolidation gates, and git-drift handoffs. |
| **[Commands & Reference](docs/Commands_and_Reference_Guide.md)** | All `4` MCP tools, `python3 -m homunculus` CLI subcommands, installer flags, and pack scripts. |
| **[Workflows & Skill Packs](docs/Workflows_and_Skill_Packs_Guide.md)** | `6` Core workflows (`core`, including `prompt-forge`), `3` optional packs (`memory`, `studio`, `hardware`), and data safety gates. |
| **[FAQ](docs/FAQ.md)** | Direct answers on Obsidian, Nomic primary vs. `fts5_fallback`, CoreGuard read-only safety, entity isolation, and troubleshooting. |
| **[Upgrade Guide](HOMUNCULUS_UPDATE.md)** | Safe read-only inspection, upgrade, and rollback workflow (`scripts/install.py --upgrade` / `--sync-installed`). |
| **[Architecture](ARCHITECTURE.md)** | Acyclic 4-layer DAG, module map, and engine-vs-data boundaries. |
| **[Changelog](CHANGELOG.md)** | Release history and upgrade impact tables (`r2.1.0` and earlier). |

---

## License

Licensed under the [Apache License 2.0](LICENSE) — built by **[Alchemical-3D](https://github.com/Alchemical-3D)**.

<!-- mcp-name: io.github.Alchemical-3D/homunculus -->
