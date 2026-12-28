---
name: problem-solve
description: >-
  Deep empirical root-cause problem solving for complex engineering issues where
  leaving a defect breaks the system and fixing it naively breaks the foundation.
  Triggers on `/problem-solve` (or `resume <phase>`, `--serial`). Executes a
  6-phase, 3-gate empirical loop: Pre-Flight Foundation Seed -> Deep Root Analysis
  & Area Inspection -> Multi-Angle Solutions -> Parallel CoW Sandboxing ->
  Empirical Cross-Cut & Synthesis -> Second-Round Hardening Re-Test -> Verified
  Apply & Decision Record.
---

# Empirical Root-Cause Problem Solver (`problem-solve`)

Resolves high-stakes engineering defects bound between *broken product* and *foundation risk* using **parallel CoW sandboxing**, **empirical cross-cutting**, and **second-round hardening verification** under the `AGENTS.md` Priority Law (`1. Accuracy & Truth > 2. Data Safety > 3. Efficiency > 4. Speed`).

---

## 1. Non-Negotiable Operating Rules
1. **Origin-Only Fixes (No Masking):** Fix where the defect *originates*, never where it is *observed*. Every candidate diff is audited deterministically via `problem_solve.py --audit-diff` (suppressions, swallowed errors, sleeps, symptom-site guards, test erosion disqualify an option unless declared as `SHIM(<slug>): <exit condition>`).
2. **Zero Silent Regressions (Existing-System Protection):** Damaging existing systems or triggering regressions without **express user permission** is strictly prohibited. Any candidate or synthesis that breaks an existing test, contract, or pinned foundation invariant (`projects/<proj>/memories/*.md` in v2 vaults, or legacy `SUBSYSTEM-INVARIANTS`) MUST be surfaced front and center at the active gate for explicit user discussion before proceeding.
3. **Evidence Labels:** Tag every factual claim `[CONFIRMED]` (`file:line` or command), `[INFERRED]`, or `[VERIFY]`. Never present `[INFERRED]`/`[VERIFY]` as fact.
4. **Parallel-By-Default Isolation (`Live Host Mutations: 0`):** Explore and sandbox candidate angles concurrently (`homunculus_sandbox`) without mutating live host files. Pass `--serial` only when explicitly requested or hardware-constrained.
5. **No Recommendation Before Empirical Cross-Cut:** Present Phase 2 angles neutrally so early options do not anchor the decision.
6. **Quarantined Scratch & Verified Decision Record:** Keep in-flight scratch (`run_state.json`, candidate patches, `sandbox_matrix.json`, raw `ledger.md`) isolated in the run scratch directory (`problem_solve/<Project>/YYYY-MM-DD_<slug>/`) and verify the final `decision_record.md` via `homunculus_verify` (`VRF-<12hex>`).

---

## 2. Six-Phase Empirical Procedure (`3` High-Leverage Gates)

Read [`references/playbook.md`](references/playbook.md) once at Phase 0 for templates, masking taxonomy, and the Solid-Line Gate Card format.

### Phase 0 — Pre-Flight Foundation Seed (`1` CLI Call)
Run:
`python3 -B <installed_root>/skills/problem-solve/scripts/problem_solve.py --context-seed --project <Project> --problem "<description>" [--repo <repo_dir>] [--serial] --json`
Initializes the quarantined `problem_solve/<Project>/YYYY-MM-DD_<slug>/` workspace (`run_state.json`, `ledger.md`), loads pinned project invariants (when memory is active), and captures git baseline state. For `/problem-solve resume <phase>`, run `--status --run-dir <dir>` and reload `ledger.md`.

### Phase 1 — Deep Root Analysis & Area Inspection
1. **Reproduce deterministically** (failing test/command `[CONFIRMED]`). Do not proceed on an unreproduced defect without explicit user consent.
2. **Map the Binding Tension:** State explicitly what remains broken without a fix vs. which pinned invariants / foundation contracts are at risk.
3. **Inspect the Area:** `git log` origin, causal chain (`file:line`), root layer, defect class, detection gap, and nearby commits. Log dead ends, surprises, and cracks in `ledger.md`.
- **⏸ GATE 1:** Emit the Solid-Line Gate Card with the Problem Statement, Foundation Boundary Map, and *Road so far*. Ask the user to confirm the root cause and state **what is coming next** (*Forward Fit*).

### Phase 2 — Multi-Angle Solution Design (`>= 3` Distinct Roles)
Design at least 3 structurally distinct options (spawn parallel read-only/branch subagents when the harness supports them and scope justifies it unless `--serial`; otherwise draft distinct angles in-context):
- **Option A — Root-Site Fix** (corrects defect at origin)
- **Option B — Class Eliminator** (makes the defect class impossible via types/invariants/schema)
- **Option C — Structural Option** (refactors contract, data flow, or ownership boundary)
- *(Optional `SHIM` only when root cause is genuinely external/unreachable, with explicit exit condition).*
Steelman each option, check against pinned foundation invariants and masking rules, and withhold any recommendation.
- **⏸ GATE 2:** Emit Gate Card + *Road so far*. Ask the user which angles to advance to empirical sandboxing (add/drop/reshape).

### Phase 3 — Parallel Isolated CoW Sandboxing (`Live Host Mutations: 0`)
Run each approved candidate patch in parallel inside isolated CoW sandboxes:
`python3 -B <installed_root>/skills/problem-solve/scripts/problem_solve.py --sandbox-eval --repo <repo_dir> --run-dir <run_dir> --candidate A=<a.patch> --candidate B=<b.patch> [--serial] --cmd <test_cmd...>`
Capture hard telemetry per angle from `--cmd` (include repro, regression/invariant tests, and adversarial fault assertions inside `--cmd`), deterministic `--audit-diff` masking result, and `SBX-<id>` receipts. Log failures/surprises to `ledger.md`.

### Phase 4 — Empirical Cross-Cut & Synthesis
Using real Phase 3 telemetry:
1. **Empirical Pairwise Matrix:** Compare conflicts, complements, shared assumptions, and what sandbox data proved vs. disproved.
2. **Cross-Cut Synthesis (`S1`, optional `S2`):** Combine winning mechanisms from distinct angles into an optimized, hardened solution; retire disproven angles as `Dead ends`.
3. **Full Sibling Sweep & 9-Dimension Blast Radius:** Search the codebase for all instances of the defect class; score options lexicographically (`Truth > Data Safety > Efficiency > Speed`).

### Phase 5 — Second-Round Hardening Verification
Sandbox the synthesized candidate(s) (`S1`...) in a **fresh** CoW run (`--sandbox-eval`) against the expanded matrix inside `--cmd` (repro + sibling-sweep coverage + full blast-radius suite + adversarial fault tests + in-sandbox `homunculus audit` boundary/portability checks if applicable) alongside `--audit-diff`. Compare predicted vs. actual blast radius.
- **⏸ GATE 3 (Final Decision Gate):** Emit the Solid-Line Decision Card with hardened `S1` (and `S2` if applicable), `SBX-...` receipts, explicit **Regression / Existing-System Impact** check, empirical reasons losing angles were retired, Blast Radius, and Crack Triage (`Blocking` / `Same-class` / `Independent`). User approves the fix in **one** decision (zero extra round-trips).

### Phase 6 — Live Apply & Verification (`1` Clean Pass)
1. Apply the approved hardened solution to the live repository and verify tests + `pre-commit-gate` (`homunculus_audit` `boundary_worktree` / `portability`, `0` unapproved regressions).
2. Write `decision_record.md` and verify it via `python3 -B <installed_root>/skills/problem-solve/scripts/problem_solve.py --verify <decision_record.md> --run-dir <run_dir> [--repo <repo_dir>] --sources <sources...>` (stamps `VRF-<12hex>` and refreshes the VRF registry hash).

---

## 3. Optional Local-Sidecar Acceleration (`Zero-Coupling / Never Gated`)
If a local code-reading/review sidecar is already active in the session, opportunistically offload heavy context work (`>= 4 KB` reads, sandbox log sieving, or diff review) to save quota and wall-clock time.
- **Standalone Guarantee:** Never require or gate `/problem-solve` on sidecar availability; if absent, offline, or degraded, execute natively via `read` and `homunculus_sandbox` with identical rigor.

---

## 4. Stop & Escalation Conditions
- **Halt immediately** on: unreproduced defect (without user consent), **any unapproved regression or existing-system damage** (`regression_alert: true`), `MASKING_DETECTED` (undeclared), `Live Host Mutations > 0`, unresolved `Blocking` crack, or `homunculus_verify` failure.
