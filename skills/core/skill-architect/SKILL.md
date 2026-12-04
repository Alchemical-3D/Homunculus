---
name: skill-architect
description: Two-mode skill builder and non-destructive hygiene auditor preventing trigger collisions, rule duplication, and prompt bloat.
---

# Skill Architect

Enforces `1. Accuracy & Truth > 2. Efficiency > 3. Data Safety > 4. Speed` and `Chesterton's Fence` when creating, extending, or auditing skills and rules.

## Mode 1 — Synergistic Skill Builder (`Create / Extend`)
1. **Overlap Check First:** Inspect existing `plugin/rules/` and `skills/` before creating a new skill. Prefer extending an existing skill over spawning a redundant one.
2. **Delta-Only Authoring:** Never repeat always-on rules (`plugin/rules/homunculus.md`) inside a skill. Keep `SKILL.md` concise, procedural, and bound to exact MCP tools (`homunculus_memory`, `homunculus_verify`, `homunculus_audit`, `homunculus_sandbox`) or CLI subcommands.
3. **Engine vs. Data Separation:** Keep skills stateless and read-only when installed; store dynamic user state exclusively inside `<memory_root>/` or workspace config.

## Mode 2 — Permission-Based Cleanup Protocol (`Audit / Consolidate`)
1. Audit skills and rules for trigger collisions, duplicated always-on prose, stale CLI flags, and mid-task churn patterns.
2. Present tiered, opt-in proposals (`[KEEP — DOMAIN SPECIFIC]`, `[SUGGESTED TRIM]`, `[CANDIDATE MERGE]`, `[TURN-WASTE HAZARD]`) with `Chesterton's Fence` rationale—never auto-delete user customizations without explicit approval.
