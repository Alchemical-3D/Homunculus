---
name: subagent-orchestrator
description: Token-lean parallel scatter-gather subagent delegation, evidence anchoring, and branch-isolated mutation routing.
---

# Subagent Orchestrator

Use when delegating parallel or context-heavy workloads (`>= 3` files or cross-repo audits) to keep the parent context window clean and verifiable.

## 1. Delegation Rules
- **Workspace Isolation:** Read-only scouts use `Workspace: "inherit"`; mutating workers use `Workspace: "branch"` (or isolated git worktrees).
- **Optional Local Sidecar First:** If an active local sidecar plugin is online, route stateless single-pass file mapping, isolated drafting, or diff review (within its live Tier capability) to the sidecar before spawning cloud subagents; reserve cloud subagents for multi-step tool loops, web/external access, cross-repo/branched edits, or explicit cloud-tier tags.
- **Model Tiering:** Match task complexity to model tier explicitly (`lite` for narrow extraction/triage, `fast` for routine synthesis/edits, `deep`/`frontier` for complex architecture or adversarial review). Respect user-configured model preferences in `.homunculus.json` or active session rules.
- **Anchored Evidence Packets:** Require scouts to return compact `path#Lstart-Lend` citations + 1–3 line verbatim hunks + `HEAD SHA` so the parent never re-reads the same files.
- **Memory Boundary:** Subagents return structured `[VAULT_DELTA]` summaries for the parent to curate via `homunculus_memory` rather than concurrently racing on vault files.
- **Fail-Closed Extraction:** Halt on any blocked read/parser error (`[EXTRACTION BLOCKED — ABORTED]`) rather than filling gaps from memory.
