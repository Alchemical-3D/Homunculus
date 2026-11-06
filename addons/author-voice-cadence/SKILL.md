---
name: author-voice-cadence
description: Optional side-loaded Drop-In add-on skill. Use whenever ingesting an author's writing/devlog corpus (Discord exports, Markdown blogs, engineering notes), drafting or editing long-form technical content (READMEs, Assembly Guides, devlogs, runbooks, blog posts) to match the author's natural writing voice and cadence, or running the Continuous Edit-Diff Learning loop (/learn) after the author revises a draft.
---

# Author Voice & Cadence Studio (`addons/author-voice-cadence` — Drop-In Add-On)

This module is packaged as a **side-loaded Drop-In Add-On** inside `Homunculus/addons/author-voice-cadence/` because extracting an authentic voice profile requires the installer's own historical writing corpus (blog posts, devlogs, or Discord/forum exports) once they have time to gather it.

> **Priority Invariant (`Accuracy & Truth > Voice Style`)**:
> Factual engineering accuracy (`verifiable-accuracy.md`) always outranks stylistic cadence. Never alter a numeric specification, tolerance, part identifier, or `[TBD: <var>]` marker to make a sentence sound smoother.

---

## 1. Zero-Install Drop-In Activation

To enable `author-voice-cadence` in your workspace (with zero `pip` packages, zero admin permissions, and zero IT friction):

1. **Drop-In Activation**:
   - Copy or move `addons/author-voice-cadence/` into `skills/author-voice-cadence/`, **OR** reference `addons/author-voice-cadence/SKILL.md` directly in your prompt.
   - Optionally re-run `python3 <HOMUNCULUS_ROOT>/scripts/build_adapters.py --workspace <workspace>` if you want client adapter tables refreshed automatically.
2. **Prepare Your Writing Corpus Inbox**:
   - Place exported `.md`, `.txt`, `.json`, or `.csv` writing samples (or a Discord GDPR message export folder) into a local corpus directory (e.g., `./voice_inbox/`).

---

## 2. Pre-Flight Foundation Checks

1. **Verify Voice Profile Readiness**:
   - Check whether a calibrated voice profile (`Voice_Profile.md`) and stylometric report (`Cadence_Telemetry_Report.md`) already exist in the project or memory root.
   - If no corpus has been ingested yet, run Gate 1 ([`extract_voice_cadence.py`](scripts/extract_voice_cadence.py)) on the user's writing inbox or use [`Voice_Profile_Template.md`](templates/Voice_Profile_Template.md) to initialize baseline register settings.
2. **Select Target Register Mode**:
   - **Mode A (Devlog / Architecture Narrative)**: Project introductions, engineering trade-offs, iteration logs, and physical/causal explanations.
   - **Mode B (Hands-On Build / Assembly / Runbook Guidance)**: Direct shop-floor / terminal coaching, calibration steps, and assembly walkthroughs.

---

## 3. Step-Level Verification Gates

### Gate 1 — Extract Stylometric & Cadence Telemetry (`extract_voice_cadence.py`)
Run the pure-stdlib stylometric extractor across your corpus inbox to measure sentence-length bands, beat-to-beat burstiness (`|S_{i+1} - S_i|`), paragraph chunking, clause-pivot connectors, contraction habits, and stratified verbatim exemplars:

```bash
python3 <HOMUNCULUS_ROOT>/addons/author-voice-cadence/scripts/extract_voice_cadence.py \
  --inbox ./voice_inbox \
  --scope all \
  --min-words 60 \
  --output ./memory/Voice_Cadence_Telemetry.md
```

Optional domain tier mapping can be supplied via `--tier-config path/to/tier_rules.json` (zero personal or third-party server names are hardcoded).

### Gate 2 — Apply Quantitative Cadence & Anti-AI Trope Guardrails
When drafting long-form prose:
- Match the author's measured **5-band sentence length distribution** and **beat-to-beat swing** (alternating brisk `3–9` word verdicts with `18–35` word causal explanations rather than uniform `18–22` word LLM monotone).
- Eliminate generic AI filler tropes (`delve`, `tapestry`, `testament to`, `it's worth noting`, `moreover`, `furthermore`, `utilize` instead of `use`).

### Gate 3 — Post-Draft Fact & Claim Verification (`verify_claims.py`)
After applying voice and cadence styling to any technical document, run `<HOMUNCULUS_ROOT>/skills/claim-verification/scripts/verify_claims.py` against the primary engineering sources to verify that zero numbers, units, part IDs, or `[TBD: ...]` tags were drifted during prose polishing.

### Gate 4 — Continuous Edit-Diff Learning Loop (`/learn`)
Whenever the user manually edits a drafted document, diff the AI draft against the user's final text and record recurring lexical swaps, sentence-splitting habits, or structural preferences into the active `Voice_Profile.md`.

---

## 4. Stop & Escalation Conditions

- **Empty Corpus Inbox**: If `--inbox` contains zero qualifying prose posts (`>= --min-words`), halt and ask the user to provide writing samples or select a manual register profile before claiming personalized voice calibration.
- **Accuracy vs. Style Conflict**: If a stylistic rewrite would obscure a required fastener length, pin assignment, or `[TBD: ...]` abstention tag, keep the explicit engineering specification unconditionally.
