---
name: claim-verification
description: Deterministic engineering accuracy, dimensional math, and citation verifier producing cryptographic VRF-<12hex> receipts.
---

# Claim Verification (`homunculus_verify`)

Use whenever authoring, auditing, or reviewing technical documentation, BOMs, schedules, hardware specs, configs, or engineering reports containing quantitative values, part identifiers, pins/ports, or component relationships.

## 1. Two-Tier Verification Discipline
- **Tier A (Pre-Cascade Halt):** When a missing specification or conflicting source value impacts downstream sizing, safety, fit, schemas, or architecture, halt and ask the engineer before continuing.
- **Tier B (End-of-Pass Audit):** Draft inline with `[TBD: <specific_missing_variable>]` placeholders (never guess ranges or drop fastener specs), then run deterministic verification:
  - MCP: `homunculus_verify(target="<draft.md>", sources=["<src1>", "<src2>"])`
  - CLI: `python3 -m homunculus verify --target <draft.md> --sources <src1> <src2>`

## 2. Hard Rules
- Never validate a file against itself or treat `Quarantine/`, `*_Lessons*.md`, dirty uncommitted edits, or unverified prose as authoritative ground truth.
- Keep verification passes concise (`<= 2` passes: Pass 1 -> consolidated fix -> Pass 2) and attach the returned `VRF-<12hex>` receipt when finalizing deliverables.
- On blocked reads or conflicting provenance (`[TBD: CONFLICT — <A> vs <B>]`), halt and surface the conflict cleanly rather than guessing.
