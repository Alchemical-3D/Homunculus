<div align="center">

# 🧬 Homunculus

**Truth, Verification, Isolated Sandboxing & Obsidian-Native Memory for Coding Agents**

[![Release](https://img.shields.io/badge/Release-r2.0.0-FF3985?style=for-the-badge)](https://github.com/Alchemical-3D/Homunculus/releases/tag/r2.0.0)
[![Pi-First](https://img.shields.io/badge/Harness-Pi--First-4DA3FF?style=for-the-badge)](docs/Quick_Start_and_Setup_Guide.md)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B%20Stdlib%20Only-2ECC71?style=for-the-badge)](ARCHITECTURE.md)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache--2.0-F2C258?style=for-the-badge)](LICENSE)

<img src="docs/images/homunculus_hero_card.svg" alt="Homunculus r2.0.0 — Truth, Verification, Isolated Sandboxing &amp; Obsidian-Native Memory for Coding Agents" width="100%" />

</div>

---

## What Homunculus Does

Coding agents are fast, but on real engineering repos they hallucinate specs, mutate host files during exploratory runs, and lose project invariants every time a chat resets. **Homunculus** (`r2.0.0`, pure Python `3.10+` stdlib, zero external telemetry) solves those three failure modes with deterministic local tooling:

1. **Stop Hallucinations (`homunculus_verify`)** — Proves technical claims, `[CALC]` dimensional math, `#L` source citations, and structured JSON key-suffix metrics against real workspace files, emitting a cryptographic `VRF-<12hex>` receipt and blocking silent guesswork.
2. **Test Without Breaking Host Files (`homunculus_sandbox`)** — Runs exploratory commands, scripts, and test suites inside an isolated `bwrap+cow` Copy-on-Write sandbox with `0` live host mutations, paired with pre-commit/pre-push secret, PII, and multi-entity boundary scanning (`homunculus_audit`).
3. **Remember Project Invariants Across Sessions (`homunculus_memory`)** — Stores project state in an Obsidian-native v2 Markdown vault (`projects/<project>/_project.md`, `memories/`, `handoffs/`) with local SQLite FTS5 + optional CPU Nomic hybrid recall, surprisal-gated curation, and git-drift session handoffs.

---

## 3-Command Quick Install (`r2.0.0` — Pi-First)

> [!NOTE]
> **Pi-First Release (`r2.0.0`):** The `v2` architecture ships first for **Pi** (`clients/pi/`). Additional harnesses will track `v2` after Pi is stamped `100%`.

```bash
# 1. Clone the official r2.0.0 release
git clone --branch r2.0.0 --depth 1 https://github.com/Alchemical-3D/Homunculus.git ~/Homunculus

# 2. Install into Pi with Core + Memory packs (add studio,hardware as needed)
python3 -B ~/Homunculus/scripts/install.py --client pi --packs core,memory --memory-root ~/Engineering/memory-v2

# 3. Verify installation health (read-only runtime + writable memory vault)
python3 -B -m homunculus status
```

- **Zero pip dependencies:** Runs strictly on Python `3.10+` stdlib.
- **Read-only runtime (`CoreGuard`):** Installed runtime files are locked read-only; your Markdown memory vault stays `100%` writable and Git-backed.
- **Zero phone-home:** No external analytics, no cloud memory sync, no background daemons.

See the [Quick-Start & Setup Guide](docs/Quick_Start_and_Setup_Guide.md) for optional packs (`studio`, `hardware`), optional `0 VRAM` CPU Nomic embeddings, and upgrading.

---

## Cumulative Verification Proof

Homunculus is benchmarked independently in **[Alchemical-Benchmarks](https://github.com/Alchemical-3D/Alchemical-Benchmarks)** using whole-suite cumulative totals (zero cherry-picked micro-slices):

| Verification Surface | Cumulative Outcome | Reproducible Proof |
| :--- | :--- | :--- |
| **Pi End-to-End Correctness** | **`100%`** pass rate · **`0`** `PRIN-09` drift across matched Pi E2E runs | [`packs/pi_e2e`](https://github.com/Alchemical-3D/Alchemical-Benchmarks/tree/main/packs/pi_e2e) |
| **Sandbox & Data Safety** | **`0`** live host mutations (`bwrap+cow`) · **`0`** secret or cross-entity leaks | [`packs/pi_e2e`](https://github.com/Alchemical-3D/Alchemical-Benchmarks/tree/main/packs/pi_e2e) |
| **Memory Recall & Isolation** | Local FTS5 + optional CPU Nomic hybrid recall · strict `entity:` firewall | [`packs/homunculus_nomic`](https://github.com/Alchemical-3D/Alchemical-Benchmarks/tree/main/packs/homunculus_nomic) |
| **Quota Footprint (Honest Trade-Off)** | **Near-neutral** — Homunculus buys **Truth & Continuity**, not token compression | [`packs/pi_e2e`](https://github.com/Alchemical-3D/Alchemical-Benchmarks/tree/main/packs/pi_e2e) |

Verified locally (`124` unit tests via `python3 -B -m unittest discover -s tests`) running inside `bwrap+cow` isolation.

---

## Documentation Map

| Guide | What You'll Find |
| :--- | :--- |
| **[Quick-Start & Setup](docs/Quick_Start_and_Setup_Guide.md)** | Pi-first `r2.0.0` install, `--packs` selection, memory initialization, and optional CPU Nomic setup. |
| **[Memory & Obsidian Vault](docs/Memory_and_Obsidian_Guide.md)** | v2 vault layout (`projects/<p>/_project.md`, `memories/`, `handoffs/`), FTS5 + Nomic hybrid search, and git-drift handoffs. |
| **[Commands & Reference](docs/Commands_and_Reference_Guide.md)** | All `4` MCP tools, `python3 -m homunculus` CLI subcommands, installer flags, and pack scripts. |
| **[Workflows & Skill Packs](docs/Workflows_and_Skill_Packs_Guide.md)** | `5` Core workflows (`core`), `3` optional packs (`memory`, `studio`, `hardware`), and data safety gates. |
| **[FAQ](docs/FAQ.md)** | Direct answers on Obsidian, Nomic embeddings, CoreGuard read-only safety, entity isolation, and troubleshooting. |
| **[Upgrade Guide](HOMUNCULUS_UPDATE.md)** | Safe read-only inspection, upgrade, and rollback workflow (`scripts/install.py --upgrade` / `--sync-installed`). |
| **[Architecture](ARCHITECTURE.md)** | Acyclic 4-layer DAG, module map, and engine-vs-data boundaries. |
| **[Changelog](CHANGELOG.md)** | Release history and upgrade impact tables (`r2.0.0` and earlier). |

---

## License

Licensed under the [Apache License 2.0](LICENSE) — built by **[Alchemical-3D](https://github.com/Alchemical-3D)**.
