# 🧩 Workflows, Skill Packs & Data Safety Guide (`r2.2.0`)

**`6` Core Workflows, `3` Optional Skill Packs & Multi-Compartment Boundary Enforcement**

---

## 1. Core Workflows (`--packs core` — Always Included)

Every Homunculus `r2.2.0` install includes `6` core skills under `skills/core/`:

| Skill | Purpose |
| :--- | :--- |
| **`claim-verification`** | Verifies technical docs, specs, `[CALC]` math, `#L` citations, and JSON key-suffix metrics via `homunculus_verify` (`VRF-<12hex>`). |
| **`engineering-sandbox`** | Runs risky commands, parsers, and test suites inside `bwrap+cow` isolation (`0` live host mutations) via `homunculus_sandbox`. |
| **`pre-commit-gate`** | Batched pre-commit and pre-push checklist: boundary audit, portability scan, VRF freshness, and clean Git hygiene. |
| **`problem-solve`** | Multi-phase empirical root-cause problem solving with isolated CoW sandboxing for complex regressions. |
| **`prompt-forge`** | Interactive multi-phase prompt launchpad for high-precision Monolithic prompts and long-horizon Prompt-Kits with regression loops, context protection, and lazy-loaded engineering/maker overlays. |
| **`skill-architect`** | Authoring and non-destructive hygiene auditing for custom skills without trigger collisions or prompt bloat. |

---

## 2. Optional Skill Packs (`--packs`)

Enable only the packs your projects need:

| Pack | Skill Directory | What It Adds |
| :--- | :--- | :--- |
| **`memory`** | `skills/packs/memory/memory` | `homunculus_memory` tool (`kickstart`, `recall`, `remember`, `update`, `handoff`, `distill`) and Obsidian-native v2 vault workflows. |
| **`studio`** | `skills/packs/studio/visual-studio` | SVG engineering diagrams (`render_diagram.py`), showcase image cards (`format_image.py`), and Markdown doc auditing (`audit_repo_docs.py`). |
| **`hardware`** | `skills/packs/hardware/hardware-cad-inspector` | Deterministic STEP/STL outer envelopes, mesh volumes, STEP-STL parity, and `.cfg` pinout telemetry (`inspect_hardware_ecosystem.py`). |

---

## 3. Data Safety & Boundary Firewall

Homunculus enforces strict data boundaries locally with zero external telemetry:

- **Secret & PII Firewall (`boundary_staged` / `boundary_worktree`):** Blocks commits and pushes containing private keys, `.env*` secrets, OAuth credentials, or cross-entity data leaks, including compressed Office/ZIP artifacts and UTF-16/binary payloads.
- **Compartment Isolation:** Enforces `entity:` and `compartment:` (`private`, `public`, `cleanroom`) separation across repos and memory vaults.
- **Portability Scanner (`portability`):** Flags hardcoded local user paths and unintended third-party package dependencies.
- **Pre-Push Git Hook (`templates/hooks/pre-push.sh`):** Ready-to-use Git hook invoking `python3 -B -m homunculus.safety --repo "$REPO_ROOT" --push-stdin` to scan every pushed commit range before it leaves your machine.
- **CoreGuard Read-Only Runtime:** Installed runtime files are locked read-only (`0444`) so an agent cannot silently weaken its own safety rules mid-session.
