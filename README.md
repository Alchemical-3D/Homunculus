# Homunculus v2

**Portable AI Co-Engineering, Dynamic Memory & Deterministic Verification Framework** (`Apache-2.0`, Pure Python 3.10+ stdlib — `0` `pip` installs).

Homunculus gives AI coding assistants disciplined engineering rigor across software, mechanical/CAD, electrical, firmware, and systems projects under one priority law:

> **`1. Accuracy & Truth > 2. Efficiency > 3. Data Safety > 4. Speed`**

---

## Architectural Philosophy: Engine vs. Data

Homunculus v2 draws a clean line between **Immutable Core Tooling** and **Dynamic User Memory**:

- **Immutable Installed Core (`plugin/` + `homunculus/`):** Installed as a self-contained, read-only (`0444`) plugin copy protected by a lightweight `PreToolUse` CoreGuard hook (`homunculus-guard`) that blocks accidental mid-task drift while allowing clean upgrades via `scripts/install.py`. Your Git checkout remains 100% writable.
- **Dynamic Memory Store (`<memory_root>/`):** **100% outside any lock.** Every project hub, invariant table, lesson, archive, principle, and standard is plain, human-editable Markdown backed by Git and a disposable `.cache/memory_fts.db` SQLite FTS5 cache (`< 10 ms` warm recall, strict SQL entity isolation, zero manual-edit policing, and optional local `/v1/embeddings` RRF hybrid search).
- **100% Standalone & Composable:** Ships with a lean ~2.5 KB always-on rule, zero coupling to any other plugin, and clean namespace isolation (`homunculus-guard`, `homunculus` MCP server).

---

## Quick Start (Recommended: AI-Guided Install)

Point your AI assistant to [**`HOMUNCULUS_START_HERE.md`**](HOMUNCULUS_START_HERE.md) (or [**`HOMUNCULUS_UPDATE.md`**](HOMUNCULUS_UPDATE.md) for upgrades and v0.3.x vault migrations), or install directly:

```bash
bash ./install.sh --client antigravity --packs core
# Optional packs: studio, hardware, learning, voice, or all
```

---

## Core Surface (4 MCP Tools = 1-to-1 CLI Parity)

| MCP Tool | CLI Equivalent | Capability |
| :--- | :--- | :--- |
| **`homunculus_memory`** | `python3 -m homunculus memory ...` | `kickstart`, `preflight`, `recall`, `add`, `set_status`, `handoff`, `sync_tree`, `audit`, `promote_principle`, `migrate`, `init` |
| **`homunculus_verify`** | `python3 -m homunculus verify ...` | Deterministic claim, dimensional math & citation verification (`VRF-<12hex>` receipt) |
| **`homunculus_audit`** | `python3 -m homunculus audit ...` | Multi-encoding secret & compartment boundary scan, zero-PII portability check, memory hygiene, optional repo docs audit |
| **`homunculus_sandbox`** | `python3 -m homunculus sandbox ...` | Cross-OS Copy-on-Write (`bwrap`/APFS/isolated copy) dry-run validation |

---

## Modular Packs (`--packs`)

- **`core` (default):** Lean rules + `project-memory`, `claim-verification`, `pre-commit-gate`, `engineering-sandbox`, `subagent-orchestrator`, `skill-architect`.
- **`studio`:** `doc-and-card-studio`, `visual-studio` (engineering docs, BOMs, SVG diagrams, showcase cards).
- **`hardware`:** `hardware-cad-inspector` (pure-stdlib STEP/STL envelopes, mesh volumes, Klipper `.cfg` telemetry).
- **`learning`:** `teach-me` (isolated study briefs and datasheet cards).
- **`voice`:** `author-voice-cadence` (stylometric voice calibration).

---

## License
Released under the **Apache-2.0 License** (`LICENSE.md`) by **Alchemical-3D**.
