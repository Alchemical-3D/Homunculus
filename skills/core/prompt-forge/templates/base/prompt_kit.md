# Base Mode — Prompt-Kit (Long-Horizon)
Emit 4 files (`SPEC.md`, `RUNBOOK.md`, `STATE_LEDGER.md`, `VERIFY_RUBRIC.md`) into `<target>/<Project_Slug>_Prompt_Kit/`.

## 1. `SPEC.md`
```markdown
# SPEC — [Project]
- **Goal (user-stated target):** [End-state]
- **In Scope:** [Deliverables] | **Out of Scope:** [Exclusions]
- **Binary Done Criteria:** [Verifiable completion conditions]
- **Locked Params/Units:** [Schemas, paths, pins, SI units, tolerances, versions]
- **Invariants:** `[INV-01]` [Preserved intact across all edits/reviews]
- **Open Unknowns:** `[TBD: <item>]` — [Resolve before dependent slice]
```

## 2. `RUNBOOK.md`
```markdown
# RUNBOOK — Standing Orders
## 1. Rhythm
- Read `SPEC.md`, `STATE_LEDGER.md`, `VERIFY_RUBRIC.md` first; execute **one atomic slice at a time**.
- **Completion Gate:** Declare complete only when every item has evidence and executed checks exit `0`.
- **Model Style:** [Declarative contracts + concise evidence (reasoning) | Steps/pseudocode + examples (fast/local)].

## 2. Context Protection & Clean-Milestone Compression
- **Smart-Zone (~40-60%):** Distill large logs/dumps into 3-5 lines.
- **Clean-Milestone Nudge:** Compress/handoff only after checks pass, `STATE_LEDGER.md` is updated, and workspace is coherent. Past ~50% context at that boundary, emit verbatim:
  > `[CLEAN COMPRESSION WINDOW]: Slice <N> is verified and saved in STATE_LEDGER.md. Context is ready for clean compaction or a fresh session before Slice <N+1>.`
- **No-Mid-Flow Guard:** NEVER compact mid-edit, mid-refactor, mid-math, or mid-failing-test-triage; flush paths/anchors/errors/next action to `STATE_LEDGER.md` first, then nudge.

## 3. Refinement Loops *(Optional — Include Only What Fits This Phase)*
- **Cadence:** [Per-Slice | Mid-Project Milestone | End-of-Project Hardening | Single-Pass Review]
- **Type:** [A: Automated Test-Fix *(executable phases only)* | B: Independent Fresh-Context Critique *(PASS/FAIL/BLOCKED + evidence)* | C: Blind-vs-Visible Stress Check].
- **Circuit Breakers (When Active):** NEVER weaken tests, tolerances, or `SPEC.md` invariants; escalate regressions/failures explicitly. Cap `[3-5]` auto / `[2]` critique cycles; halt after 2 identical failures or zero progress.

## 4. Guardrails ("Put Up a Sign")
- `[SIGN-01]` [Add 1-line rule whenever a failure class repeats]
```

## 3. `STATE_LEDGER.md`
```markdown
# STATE LEDGER — [Project]
- **Updated:** [Time] | **Slice:** [X/Y] | **Context:** [GREEN | CLEAN WINDOW READY | MID-STEP FLUSH REQUIRED]
- **Protected:** `[SOLVED-01]` [Verified item + evidence]
- **Completed:** [x] [Summary + check result]
- **Remaining:**
  - [ ] Slice 0 *(when unresolved placeholders exist)* — Resolve placeholders & lock baseline.
  - [ ] Slice 1 — [Next atomic target] | **[MILESTONE / HARDENING GATE]**
- **Blockers / Signatures:** `None` *(or command, error, cycle `k/max`)*
- **Decisions:** `[DEC-01]` [Decision + rationale]
- **Next Action:** [1-3 resume lines]
```

## 4. `VERIFY_RUBRIC.md`
```markdown
# VERIFY RUBRIC
## 1. Automated Checks *(Executable Phases Only — Omit Placeholder Commands on Concept/Sketch Phases)*
1. `[Command]` — **Required:** exit `0`, `0` regressions.

## 2. Independent Review (`PASS` / `FAIL` / `BLOCKED` + Evidence)
- [ ] **Spec & Invariants:** In-scope requirements met; `[INV-*]` and `Protected` items intact.
- [ ] **Edge Cases & State:** Domain failure risks handled/escalated; required fields resolved or `BLOCKED`.
```

---
**Required Phase 3 Closing Footer (Always Append After Output):**
1. **Key Guardrails (3 bullets):** Plain-language rationale for main protections.
2. **Save Offer:** Save all 4 files into `<target>/<Project_Slug>_Prompt_Kit/` on request (never flat).
3. **Quick Tuning:** Tighten, adjust loop/model class, or save to `<memory_root>/Templates/Prompts/`.
