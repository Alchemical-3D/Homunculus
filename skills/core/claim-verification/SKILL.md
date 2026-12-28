---
name: claim-verification
description: Deterministic engineering accuracy, dimensional math, and citation verifier producing cryptographic VRF-<12hex> receipts.
---

# Claim Verification (`homunculus_verify`)

Use when authoring or modifying Markdown documentation, BOMs, schedules, hardware specs, or engineering reports containing quantitative values, part identifiers, pins/ports, or component relationships. Never run `homunculus_verify` on source/config files or unmodified read-only audit inputs.

## 1. Two-Tier Verification Discipline
- **Tier A (Pre-Cascade Halt):** When a missing specification or conflicting source value impacts downstream sizing, safety, fit, schemas, or architecture, halt and ask the engineer before continuing.
- **Tier B (End-of-Pass Audit):** Draft inline with `[TBD: <specific_missing_variable>]` placeholders (never guess ranges or drop fastener specs), then run deterministic verification:
  - **Tool (Preferred):** `homunculus_verify(target="<draft.md>", sources=["<src1>", "<src2>"])`
  - **CLI Fallback (only if tool unavailable):** `PYTHONPATH=<installed_root> python3 -B -m homunculus verify --target <draft.md> --sources <src1> <src2>`

## 2. Exact Citation & Math Syntax
- **Line-range anchor:** Quote literal values/identifiers with backticked `` `rel/path.ext#L18-L18` `` (or `` `spec.md#L2` ``) matching lines in `sources`, e.g.: ``Supply rail in `config.cfg#L18-L18` is `24 V` (`shutdown_speed: 0`).``
- **Dimensional math:** Wrap derived values in explicit `[CALC: ...]` markers using source-backed operands and units, e.g.: `[CALC: 24V * 2A = 48W]`.

## 3. Hard Rules
- Never validate a file against itself or treat `Quarantine/`, `*_Lessons*.md`, dirty uncommitted edits, or unverified prose as authoritative ground truth.
- **No Speculative `[TBD]` Guesses or Cross-Material Copying:** Never add `"Recommended"` / `"typically"` pretraining ranges inside or below `[TBD: <specific_missing_variable>]`, and never copy parameters across distinct materials or entities (e.g., `ABS/ASA` settings onto `TPU` elastomers).
- **Units & Verbatim Anchors:** Preserve physical units in explicit `[CALC: ...]` math; `#Lstart-Lend` citations (`StartLine <= EndLine`, outside frontmatter/`Open [TBD]`/`[CONFLICT]`) must quote authoritative source text verbatim.
- **Anti-Snoop & `<= 2`-Pass Ceiling:** Run `homunculus_verify` at most twice (`Pass 1` -> consolidated fix -> `Pass 2`). A `VRF-<12hex>` receipt (derived from verified source hashes and bound to `target_sha256` in the registry) is issued **only** on passing runs (`exit_code == 0`); never read/grep `homunculus/claims/` (`auditor.py`, `constants.py`, `calc.py`) to reverse-engineer validator regexes during routine verification.
- **Hard Stop:** Halt with `[EXTRACTION BLOCKED — ABORTED]` on unreadable/corrupt sources, and surface conflicting provenance (`[TBD: CONFLICT — <A> vs <B>]`) cleanly rather than guessing.
