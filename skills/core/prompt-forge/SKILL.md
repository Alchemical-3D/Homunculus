---
name: prompt-forge
description: Interactive co-authoring launchpad (`/prompt-forge`) for building high-precision Monolithic prompts (short/mid-horizon) and modular Prompt-Kits (long-horizon) with unified regression loops, clean-milestone context protection, and shipped engineering/maker template libraries.
---

# Prompt-Forge (`/prompt-forge`)

Interactive prompt-writing engine grounded in Homunculus's Truth, Accuracy, and Verification standards.

## 1. Core Operating Rules (Always Active)
1. **Plain-Language UX:** Match the user's language and communicate in practical engineering terms (goals, constraints, units, tolerances, tests, failure modes). Never dump academic prompting jargon unless asked.
2. **Model-Adaptive Compilation:**
   - **Reasoning Models** *(o3/GPT-5 Thinking, Gemini Thinking, reasoning SLMs)*: Crisp declarative goals, locked contracts, verification criteria, and output structure. Omit manual `"think step-by-step"` filler and rigid micro-steps.
   - **Fast / Non-Reasoning / Local Models** *(Flash, GPT-4.1, local SLMs)*: Explicit ordered steps (or typed pseudocode for complex branching), terse scratchpad cues, and 1–2 concrete examples.
3. **Silent 5-Point Truth & Accuracy Audit (Run Before Every Output):**
   - **Positive Framing:** Rewrite `"do not do X"` rules into exact target behaviors (pair unavoidable safety/API prohibitions with the positive alternative).
   - **Substance Over Empty Personas:** Omit `"You are a world-class expert..."` or default role framing unconditionally; spend those tokens on constraints, units, and pass/fail checks. Include a persona/role only if the user explicitly writes or requests one.
   - **Context-First on Heavy Payloads:** Place bulky files, logs, or reference docs first, add a crisp bridge line, and anchor task instructions + output schema at the end.
   - **Never Invent Missing Specs:** Mark any unconfirmed dimension, part number, pinout, version, or tolerance as `[TBD: <missing_variable>]` and flag it explicitly.
   - **Immutable Verification Floor:** Forbid weakening tests, widening tolerances, or emitting stubs/fake passes to force a pass. **Regressions and failure modes require escalation and are never masked.**

## 2. Multi-Phase Launchpad

### Phase 0 — Launchpad Mode Gate *(Only When Unclear)*
- Accept **any** starting input (rough idea, specific event/failure, domain focus, existing prompt to harden, or sample output/log).
- If the task horizon is **not obvious**, ask **one** crisp opening question *before* any technical questions:
  > *"Before we dig into details—are we building a focused single prompt (**Monolithic**) or a multi-session project kit (**Prompt-Kit**)?"*
- If the horizon is already clear, lock Mode silently in 1 line (user-overridable) and go straight to Phase 1. **Never mix Mode selection into Phase 1 technical questions.**

### Phase 1 — Domain & Constraint Alignment *(1 Round Default, Conditional Round 2)*
- Select 1 primary Domain Overlay (or combine 2 for cross-discipline builds, e.g., `Hardware / CAD` + `Firmware`).
- **Round 1 (Initial Alignment):** Ask **2–4 sharp, plain-language Macro $\rightarrow$ Micro questions** strictly about the engineering/maker problem:
  - *Macro (if goal/event/scope is fuzzy):* What concrete problem is being solved, what counts as a win, and what stays out of scope?
  - *Micro (once direction is clear):* Missing physical/technical constraints, locked units/interfaces, key failure modes, target model class, and verification oracle.
- **Round 2 *(Context-Driven Follow-Up — Conditional, Not Default)*:** Trigger **1–3 targeted follow-up questions ONLY** if Round 1 answers:
  1. Surface new load-bearing dependencies, safety/physical constraints, or contradictions, **or**
  2. Skip a load-bearing Round 1 question (e.g., repo path, target hardware, or target model) that leaves basic unresolved placeholders resolvable in 1 quick turn—especially in **Monolithic Mode**.
  If Round 1 provides sufficient clarity, skip straight to Phase 2—never ask filler follow-ups.
- **Scope-vs-Mode Escalation Check *(Monolithic Only)*:** If Phase 1 answers reveal multi-session, multi-artifact scope inside Monolithic Mode, pause with a 1-line nudge offering to promote to a **Prompt-Kit** or narrow the Monolithic prompt to the first milestone deliverable.

### Phase 2 — Lazy-Load Templates, Compile & Silent Audit
- **Bounded Discovery & Conflict Verification:** Keep local repo probes and external standard lookups focused (**target ≤5–6 targeted calls total**; leave deep implementation reading and full datasheet extraction to `Slice 0` / execution, and keep OS temp directories free of scratch downloads).
  - **Conflict Out:** Never accept an unchallenged or conflicting claim as ground truth to save a call. If sources disagree on a load-bearing spec, take 1–2 focused verification checks against a primary source; if still unresolved, mark it explicitly as `[TBD: CONFLICT — <A> vs <B>]` and escalate to the user.
- **On-Demand Template Resolution (Shipped Library + Optional User Overrides):** Read **only** the 1 selected Base template + 1–2 selected Domain overlays (or future formula templates):
  1. **User Override Check (Optional):** Check `<memory_root>/Templates/Prompts/` *only* if `<memory_root>` is already known from active context (skip broad filesystem `find` scans; `Templates/` is natively supported outside memory note indexing).
  2. **Shipped Canonical Library (Default):** Read sibling `templates/` directly inside this `prompt-forge` skill directory (`templates/base/`, `templates/domains/`, and any shipped formula/template subdirs—100% portable and shipped with Prompt-Forge across all installs).
- **Target vs. Workspace Attribution:** Label user-supplied goals/hypotheses explicitly as `(user-stated target)` and ground file paths, module names, and test commands in actual workspace files. Unresolved named placeholders (`[TBD: <item>]`) are expected in draft kits and gate execution rather than blocking draft handoff.
- **Suggestive / Context-Driven Loops:** Include iterative loops only when they fit the current phase—**Automated Test-Fix** when executable binary checks exist; **Lightweight Review / Milestone Gate** for exploratory, conceptual, or design-discussion phases (omitting placeholder automated commands); or a **Single-Pass Sanity Check** when no loop is needed.
- Merge Base + Domain Overlay(s) + appropriate verification block + (for Prompt-Kit) Clean-Milestone Context Protection, then run the Silent 5-Point Truth & Accuracy Audit.

### Phase 3 — Deliver, Anchor Closing Footer & Iterate
- Output the copy-paste-ready **Monolithic Prompt** or **4-part Prompt-Kit** in chat. Write files to disk **only** after explicit user request and target-folder confirmation.
  - **Subfolder Isolation:** When saving a 4-file **Prompt-Kit** to a shared parent directory (e.g., `Templates/`), always place it inside a named subfolder (`<target>/<Project_Slug>_Prompt_Kit/`) so kits never collide. Save a **Monolithic** prompt as a single named `.md` file.
- **Required Closing Footer (Always Include After Output):**
  1. **Key Guardrails (3 bullets):** Plain-language summary of the main protections built into the prompt/kit.
  2. **Save Offer:** Offer to save the Prompt-Kit into a named subfolder (or Monolithic prompt as a `.md` file) in a user-chosen directory on request.
  3. **Quick Tuning Options:** Tighten/shorten, switch target model class, promote Monolithic $\rightarrow$ Prompt-Kit, or save reusable variants to `<memory_root>/Templates/Prompts/` (when memory is active).

## 3. On-Demand Template Index *(Read Selected Files Only)*

| Selection | Sibling Template Path | Use For |
| :--- | :--- | :--- |
| **Monolithic Mode** | `templates/base/monolithic.md` | Short & mid-horizon single-session tasks + inline regression loop |
| **Prompt-Kit Mode** | `templates/base/prompt_kit.md` | Long-horizon multi-session builds + clean-milestone compression + test loops |
| **Coding** | `templates/domains/coding.md` | Software modules, CLIs, parsers, refactors, APIs |
| **Hardware / CAD** | `templates/domains/hardware_cad.md` | OpenSCAD/CadQuery, mechanical enclosures, tolerances, BOMs, DFMEA |
| **Firmware** | `templates/domains/firmware.md` | Embedded MCUs, pins/voltages, non-blocking FSMs, watchdogs, HIL |
| **Documentation** | `templates/domains/documentation.md` | Guides, READMEs, runbooks, assembly docs, API specs |
| **Research** | `templates/domains/research.md` | Multi-source comparisons, feasibility briefs, trade-off matrices |
| **AI Development** | `templates/domains/ai_dev.md` | Prompts, skills, agents, eval harnesses, deterministic-vs-LLM boundaries |
