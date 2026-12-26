# Base Mode — Monolithic Prompt (Short & Mid-Horizon)

Use for bounded single-session tasks. Keep compact, self-contained, and high-signal (**target ~40–90 lines and 3–6 focused output sections**):
- **Existing project:** Ground metrics, invariants, and checks in the actual repo/hardware rather than generic textbook checklists.
- **Greenfield / no base project yet:** Scope constraints, metrics, and checks strictly to the user's stated goals and architecture; mark unchosen stack or baseline details as named `[TBD: <item>]` placeholders rather than padding with boilerplate.

```markdown
<!-- Place <context> FIRST whenever attaching large files, logs, or reference docs -->
<context>
[Project/workspace background, exact file paths or hardware setup, relevant constraints, and attached source payloads.]
</context>

<!-- Include bridging line when <context> is heavy -->
Using the verified context above, execute the following task:

<objective>
[Single crisp outcome statement. Clearly state what is IN scope and what is OUT of scope.]
</objective>

<constraints_and_invariants>
- [Locked units, versions, interfaces, or standards — stated as exact target behavior]
- [Protected behavior to preserve intact across all edits]
- [Explicit unknowns marked as [TBD: <variable>] — confirm with the user or halt before building on them]
</constraints_and_invariants>

<execution_guidance>
<!-- Adaptive by target model:
  - Reasoning models: declarative edge cases, required trade-offs, and concise evidence-backed output.
  - Fast/local models: ordered steps or typed pseudocode control flow + 1-2 concrete examples. -->
</execution_guidance>

<verification_loop>
<!-- Optional / Context-Driven:
  - Include this Verify-Patch-Reverify loop when the task has executable regression checks (tests, builds, CAD scripts, firmware compile) or iterative refinement needs.
  - For straightforward single-pass, conceptual, or read-only tasks, replace with a brief 1-pass sanity check against <constraints_and_invariants> and omit cycle caps. -->
1. After completing the change, run the exact verification & regression checks:
   - Check command / audit: [exact test, build, compile, render, or rubric check]
2. If any check fails or introduces a regression:
   - Diagnose and patch ONLY the verified root cause.
   - **Immutable Verification Floor:** NEVER weaken assertions, loosen tolerances, or stub out checks to force a pass; preserve all checks intact, escalate regressions and failure modes explicitly, and fix the underlying cause.
   - Re-run the FULL check suite (not just the single failing case) to confirm zero regressions.
3. Circuit Breaker:
   - Cap automated fix cycles at [2-3] and stop immediately if the exact same failure signature repeats twice.
   - Escalate the failing check, root cause, and diff clearly with concrete next options.
</verification_loop>

<output_format>
[Exact deliverable format — 3-6 focused sections tailored to the task — and crisp completion criteria.]
</output_format>
```

---
**Required Phase 3 Closing Footer (Always Append After Output):**
1. **Key Guardrails (3 bullets):** Plain-language rationale for the main protections included.
2. **Save Offer:** Offer to save this prompt as a named `.md` file in a user-chosen folder on request.
3. **Quick Tuning:** Offer to tighten, switch target model class, or promote to a Prompt-Kit.
