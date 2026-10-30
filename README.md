<div align="center">

<img src="https://raw.githubusercontent.com/Alchemical-3D/Brand/main/assets/svg/Alchemical-3D-Badge-Gradient-PRIMARY-Alchemical-3D-Logo-Gradient-PRIMARY-Transparent-Background.svg" alt="Alchemical-3D Banner" width="55%" />

# 🧬 Homunculus

**Portable Co-Engineering Rules, Anti-Hallucination Verification, Memory Architecture & Voice Calibration Suite**

[![Status](https://img.shields.io/badge/Status-Pre--Alpha-C90448.svg?labelColor=1E1E24)](#project-roadmap--open-architectural-gates)
[![Ecosystem](https://img.shields.io/badge/Ecosystem-Alchemical--3D-FF3985.svg?labelColor=1E1E24)](https://github.com/Alchemical-3D)
[![Portability](https://img.shields.io/badge/Runtime-Multi--Agent%20Portable-595959.svg?labelColor=1E1E24)](#system-architecture)
[![License](https://img.shields.io/badge/License-TBD-808080.svg?labelColor=1E1E24)](#licensing--distribution)

</div>

---

## 🧪 Why Homunculus Exists

Most AI coding and writing setups fail on real engineering work because they reward agreeable guesses over verified facts. When an agent invents a missing spec, buries an unverified assumption at step one, or flattens your technical prose into generic boilerplate, you end up spending more time untangling rework than building.

**Homunculus** is an adjacent software and AI workflow initiative under the [Alchemical-3D](https://github.com/Alchemical-3D) ecosystem, built to package our internal co-engineering architecture into a portable, user-configurable product. It's designed as a clean setup framework rather than a rigid persona or workstation-locked script bundle, so it doesn't force another author's local paths, domain assumptions, or writing quirks onto your projects.

> [!IMPORTANT]
> **Pre-Alpha Clean-Room Baseline**
> This repository is currently in local pre-alpha onboarding while we finalize multi-client rule/adapter bindings (`[TBD: bound_files_and_client_adapter_architecture]`) and commercial packaging (`[TBD: commercial_license_model]`). Every module ported into this repository must pass a deterministic zero-personalization gate before commit.

---

## 🧬 Five Core Capability Pillars

1. **Co-Engineering & Anti-Hallucination Core (`rules/` & `skills/`)**: Replaces sycophantic prompt-following with foundation-first risk checks, explicit abstention markers when source specs are missing, and deterministic symbolic claim verification (`SHA-256` receipt generation).
2. **Portable Memory & Visual-Brain Engine (`skills/` & `templates/`)**: Connects AI agents to structured Obsidian project dossiers, single-writer domain task umbrellas (`![[...]]` transclusion with zero split-brain task drift), and deterministically synced `.canvas` and `.base` visual surfaces.
3. **Author Voice & Stylometric Calibration Framework (`skills/` & `templates/`)**: Ships as a guided setup and calibration framework rather than a pre-baked author persona. Users drop their own writing samples into a local gitignored `corpus_inbox/` so the extractor calibrates sentence rhythm, register modes, and continuous `/learn` edit-diff updates to sound like *them*.
4. **Technical Diagram & Documentation Studio (`skills/` & `templates/`)**: Generates token-driven SVG and high-DPI PNG architecture diagrams, formats clean `#FFFFFF` showcase cards with baked alpha drop shadows, and audits modular Markdown repositories.
5. **Subagent Orchestration & Isolation Sandbox Bench (`skills/` & `adapters/`)**: Provides token-lean pointer briefs, epistemic tagging, and isolated copy-on-write OS dry-run and cold-start evaluation harnesses so validators and data-mutating tools are proven before promotion.

---

## 🏗️ System Architecture

```mermaid
%%{init: {"theme": "base", "themeVariables": {"darkMode": true, "background": "#1E1E24", "primaryColor": "#282830", "primaryTextColor": "#F5F5F7", "textColor": "#F5F5F7", "tertiaryTextColor": "#F5F5F7", "primaryBorderColor": "#FF3985", "lineColor": "#808080", "secondaryColor": "#363642", "tertiaryColor": "#141417", "edgeLabelBackground": "#141417"}, "flowchart": {"nodeSpacing": 24, "rankSpacing": 30, "curve": "basis", "padding": 12}}}%%
flowchart TD
    UserCfg["User Workspace & Corpus Inbox"] -->|"Guided Setup"| CoreRules["Portable Rules & Recommended Templates"]
    CoreRules -->|"Always-On Guardrails"| AdapterGate{{"Client Binding Gate"}}
    AdapterGate -->|"Universal SKILL.md"| Skills["5 Portable Capability Pillars"]
    AdapterGate -->|"Host Adapters"| Clients["Antigravity / Claude Code / Cursor / Codex"]
    Skills -->|"Deterministic CLI Oracles"| Verify["Claim Verifier + Vault Sync + Sandbox"]
    Verify -->|"0-PII Clean-Room Check"| Output[("Verified Deliverables & Living Memory")]

    classDef brandPink fill:#282830,stroke:#FF3985,stroke-width:2.5px,color:#FFFFFF;
    classDef brandCrimson fill:#282830,stroke:#C90448,stroke-width:2.5px,color:#F5F5F7;
    classDef brandGate fill:#363642,stroke:#FF3985,stroke-width:2px,color:#FFFFFF;
    classDef brandGunmetal fill:#24242B,stroke:#595959,stroke-width:2px,color:#F5F5F7;
    classDef brandSlate fill:#24242B,stroke:#808080,stroke-width:2px,color:#B4B4C0;

    class CoreRules,Skills brandPink;
    class Verify brandCrimson;
    class AdapterGate brandGate;
    class UserCfg,Clients brandGunmetal;
    class Output brandSlate;
```

---

## 📂 Repository Layout

| Directory | Role |
| :--- | :--- |
| `rules/` | Portable always-on rules and recommended rule templates for co-engineering discipline and closed-world truth. |
| `skills/` | Modular `SKILL.md` runbooks paired with zero-dependency Python verification, memory, voice-calibration, and diagram CLIs. |
| `adapters/` | Client-binding configurations resolving rule loading, bound reference files, subagent delegation, and sandbox execution across AI runtimes (`[TBD: bound_files_and_client_adapter_architecture]`). |
| `templates/` | Uninitialized voice/cadence profile templates, Obsidian dossier/umbrella skeletons, and starter diagram palettes/blueprints. |
| `scripts/` | Guided bootstrapper, voice onboarding CLI, and the deterministic zero-personalization / portability audit gate. |
| `tests/` | Synthetic control and adversarial `+faults` fixtures proving every validator fails closed on bad inputs. |

---

## 🧭 Project Roadmap & Open Architectural Gates

Keep in mind though, moving an R&D workflow from a single workstation into a clean multi-client product requires solving two foundational problems before porting bulk skill code:

- **Bound-File & Runtime Adapter Architecture (`[TBD: bound_files_and_client_adapter_architecture]`)**: Several high-leverage behaviors rely on files bound outside a standalone skill folder—specifically always-active global rules, living vault standards, and host-specific subagent or sandbox primitives. Phase 1 evaluates how each bound layer should be packaged across Antigravity, Claude Code, Cursor, and Codex (whether as core rules, recommended rule templates, self-contained skill bundles, or thin client adapters) so nothing silently degrades on another runtime.
- **Voice Setup UX (`skills/` & `templates/`)**: Packaging the stylometric extractor and `/learn` edit-diff loop as an interactive onboarding workflow with blank starter templates, ensuring zero author bleed from upstream R&D.
- **Deterministic Clean-Room Gate (`scripts/`)**: Automated pre-commit verification blocking hardcoded local paths, personal handles, external project identifiers, or non-template corpus artifacts.

---

## 📜 Licensing & Distribution

Homunculus is developed under the **Alchemical-3D** umbrella as a commercial-track portable skill and support offering. Final licensing and tier packaging are currently tracked under `[TBD: commercial_license_model]`, and all rights remain reserved while the repository operates in local/private pre-alpha development.

For ecosystem inquiries, reach out at [we@alchemical3d.net](mailto:we@alchemical3d.net) or connect in the [Alchemical-3D Discord](https://discord.gg/aE49DW2xXe).

***
*Documentation prepared with AI editorial assistance • Engineered & maintained by Alchemical-3D.*
