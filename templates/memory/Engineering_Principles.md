---
title: "{{MEMORY_TITLE}} — Cross-Cutting Engineering Principles"
entity: "shared"
compartment: "cleanroom"
note_type: "engineering_principles"
authoritative: false
last_synced: "{{DATE}}"
---

# {{MEMORY_TITLE}} — Cross-Cutting Engineering Principles (`PRIN-xxx`)

> **Project-Agnostic Principles Hub (`entity: "shared"` | `compartment: "cleanroom"` | `authoritative: false`)**:
> Stores transferable engineering principles, architectural trade-offs, empirical dead-ends, and reusable wins promoted via **mutual Engineer $\leftrightarrow$ AI sign-off** (`sync_memory.py --promote-principle ... --user-confirmed --reason "..."`).
> - **Zero Entity Bleed (`[PRINCIPLE_ENTITY_BLEED_BLOCKED]`)**: Every entry is deterministically sanitized so zero client names, project stems, `LL-xxx` ticket IDs, or local workstation paths ever enter `Principles/`. Authorized provenance lives solely in `0600` `Directory/lineage_registry.json` (`--trace-lineage <PRIN-ID|LIN-ID>`).
> - **Active Window & Truth Firewall**: Maintains `<= 3` `TIER0` + `<= 15` unscoped (`<= 24` total) full-context principles paginated across `Engineering_Principles.md` & `Pages/Engineering_Principles_Vol_NN.md` (graduating stabilized `TIER3`–`TIER5` entries to `0444` `Archive/Engineering_Principles_Archive*.md`). Excluded from `verify_claims.py --sources` quantitative whitelists (`[GUARDRAIL CONTEXT ONLY]`).

---

## 1. Cross-Cutting Principles Ledger (`4` Archetypes: `trap` · `dead-end` · `trade-off` · `win`)

| ID | Archetype | Tier | Date | Scope | Transferable Principle Summary | Lineage Receipt |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- |

---

## 2. Active Cross-Cutting Principles (`TIER0` & `TIER2`)
