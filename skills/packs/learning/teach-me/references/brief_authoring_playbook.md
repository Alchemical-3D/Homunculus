# `Brief+` Subagent Authoring, `[CALC]` Dimensional Math & Promotion Playbook

> **Audience**: Delegated `teach-me` throw-away subagents (or dedicated standalone study windows).
> **Anti-Snooping Law (`plugin/rules/homunculus.md` Two-Mode `.py` Rule)**: During routine `Brief+` authoring, **never** read, `grep`, `sed`, `cat`, `import`, or `python3 -c "open(...)"` `homunculus_verify` or `teach_brief.py` source code unless porting, auditing, or diagnosing a traceback. `teach_brief.py --verify` executes `homunculus_verify` deterministically for you—rely strictly on its CLI `[Hint]` diagnostics and the closed-world rules below.

---

## 1. Mode A — Fast-Path `Brief+` Execution (`Minimal Turns, <= 2 Shell Calls`)

### Step 1: Parallel Turn-1 Read Batch (`Zero Serialized Reads, Trusted Seed Pack, Conditional Redacted Web Research`)
1. Issue **all** initial `read_file` calls (`brief_authoring_playbook.md`, the `0600` `seed_pack_path` JSON when provided, and the `1–2` authoritative `--sources` files from the Context Seed, `3` max) **in a single parallel batch** (never read `--sources` one file per turn). `read_file` already prefixes every line with its exact 1-based line number (`1: ...`, `2: ...`)—**never** run `python3 -c "open(...).readlines()"`, `nl`, `sed`, or `awk` shell commands to re-read `--sources`. `seed_pack_path` delivers pre-verified `recalled_guardrails` (`[MEMORY GUARDRAIL: <ID>]` capsules), `architecture_sections`, `telemetry_highlights`, `dirty_worktree_warning`, and `thread_context_verbatim` at memory speed (`0` extra lookups needed unless standalone without a seed pack, where `<memory_root>/Directory/<Entity>_Directory.md` resolves paths without `ls`/`find`).
2. **Zero Extra Skill/Reference/Test Reads After Turn 1**: After your Turn-1 `read_file` batch completes, **never** call `read_file` on `SKILL.md`, `README.md`, `references/*`, or `tests/*`.
3. **Conditional External Science (`search_web` + Mandatory `--redact-query`) & Shell Ceiling (`1` Local / `<= 2` Web)**:
   - Execute **`1` shell command** (`teach_brief.py --verify`) on pure local queries, or **`<= 2` shell commands** (`teach_brief.py --redact-query "<q>"` $\rightarrow$ `search_web` $\rightarrow$ `teach_brief.py --verify`) ONLY when unrecorded external physics, thermodynamics, standards, or COTS behavior is required (`0` `search_web` calls on pure local queries).
   - **Mandatory Outbound Redaction**: Before calling `search_web`, pass your candidate query through `python3 <HOMUNCULUS_ROOT>/skills/teach-me/scripts/teach_brief.py --redact-query "<candidate_query>"` and use **only** the printed `redacted_query` (never leak `<Entity>`, `<Project>`, codenames, OS paths, or SHAs; parent `--attest-subagent` blocks `UNREDACTED_WEB_SEARCH_LEAK`). Whenever `search_web` is called, list cited URLs/titles in frontmatter `external_references: ["..."]` and prefix external constants/laws in Sections 1–2 with `[EXTERNAL SCIENCE]` (`UNDECLARED_EXTERNAL_WEB_USAGE` fails closed if omitted).
   - *Only additional shell exception*: For raw `.step`/`.stl` outer CAD envelopes when `<Project>_Hardware.md` lacks the dimension and `hardware-cad-inspector` is installed, run `inspect_hardware_ecosystem.py --repo <path_to_repo>` (read-only `--repo` only; never `--sync-manifest`). **Never** run `ls`, `mkdir -p`, `git`, `python3 -c`, or `--promote` inside the `/teach-me` subagent, and **never** spawn nested subagents.
4. **Strict Read-Only Guarantee**: Never edit repository files or `<memory_root>/` files during `/teach-me` (`FORBIDDEN_WRITE_OUTSIDE_STUDY_BRIEFS` fails closed).

### Step 2: Direct `write_file` Using the Canonical `Brief+` Skeleton (`Zero `--init-brief` Round-Trip`)
Write `<study_briefs_root>/<Project_or_General>/YYYY-MM-DD_<Draft_Slug>.md` directly via `write_file` (`write_file` creates parent directories automatically—never run `mkdir -p` via shell) using the exact frontmatter and 4-section structure below (`teach_brief.py --verify --auto-slug` in Step 3 automatically creates `<study_briefs_root>/README.md` and snaps the filename to clean whole-word `YYYY-MM-DD_<Subject>_on_<Impact>.md`):

````markdown
---
title: "<Subject X> — Impact on <Subject Y>"
subject: "<Subject X>"
impact_on: "<Subject Y>"
domain: "<mechanical|electrical|firmware|cabling|software|hybrid>"
project: "<ProjectName_or_General>"
entity: "<EntityName>"
compartment: "<private|public|cleanroom>"
model_tier: "<gemini-4-hydrogen-high|gemini-4-hydrogen-xhigh|gemini-4-neon-high|gemini-4-carbon-high>"
external_references: []
type: "study-brief"
status: "UNPROMOTED_STUDY_BRIEF"
consumed_by_memory: false
vrf_receipt: "UNVERIFIED"
created_at: "YYYY-MM-DD"
---

<!-- FIRST-PRINCIPLES-THEORY:START -->
# 🧠 Engineering Brief+: <Concise Subject X> → <Concise Subject Y>

> [!NOTE]
> **Non-Consumed Study Brief (status: UNPROMOTED_STUDY_BRIEF)**
> Stored in study_briefs/ adjacent to memory/. This brief is quarantined from automatic memory indexing and truth-oracle source whitelists until explicitly promoted.
> - **Domain**: <domain> | **Project Context**: <project> (entity: <entity>)
> - **Verification Receipt**: UNVERIFIED | **Source Hashes**: PENDING

---

## 1. Core Mental Model
- **First-Principles Mechanism**: 3–5 concise bullets explaining the physical, electrical, mechanical, firmware, or algorithmic mechanism (place generic CLI syntax, protocol framing, `[EXTERNAL SCIENCE]` literature constants, and symbolic LaTeX equations like $\Delta P \propto D_i^{-4}$ here).
- **Governing Scaling / System Law**: State the governing scaling, architectural, or physics relationship (use `[CALC: <lhs> = <rhs_val> <unit>]` ONLY across verified single-dimension units `mm`, `mm3`, `V`, `A`, `W`, `ohm`, `N`, `m`, `Nm`, `L/min`, `min`, `L`, `s`, e.g., `[CALC: <V_in> / <R_load> = <I_out> A]`, OR dimensionless ratios for power-law scaling such as `[CALC: <ratio_expr> = <scalar>]` (`(<d_base> / <d_cand>)**4`); **omit `[CALC: ...]`** on non-quantitative software/licensing topics and avoid compound units like `mm2` or `m/s` inside `[CALC]`).
- **Key Boundary Condition**: Threshold or state boundary where nominal behavior breaks down.

## 2. Relational Impact Vector
- **Causal Coupling Chain**: **<Subject X>** $\rightarrow$ *(Coupling Mechanism)* $\rightarrow$ **<Subject Y>**.
- **Trade-Off & Failure Envelope**:

| Parameter Shift | Primary Effect on <Subject Y> | Secondary Bottleneck | Failure Mode Past Limit |
| :--- | :--- | :--- | :--- |
| **Increase $\uparrow$** | Direct impact | Trade-off | Physical/system failure |
| **Decrease $\downarrow$** | Direct impact | Trade-off | Physical/system failure |
<!-- FIRST-PRINCIPLES-THEORY:END -->

---

## 3. Active Engineering Context Overlaps

### Overlap Example 1: Direct Touchpoint in <Project>
- [VERIFIED FACT] Concrete touchpoint using ONLY exact literals/quantities present in --sources (Source: `<source_path>#L<start>-L<end>`).
  Anchor:
  ```text
  Exact 1-3 line verbatim slice copied from /abs/path/to/source#L10-L12
  ```
- [MEMORY GUARDRAIL: <ID>] Optional qualitative design guardrail recalled in `seed_pack_path` (`recalled_guardrails`) without quoting unbacked numbers absent from `--sources`.
- **Engineering Impact in Context**: How <Subject X> affects this verified component, script, or parameter.

---

## 4. Actionable Engineering Guardrails
1. **<Check 1>**: Concrete operational check using numbered items `1.`, `2.` (never `- [ ]` checkboxes, so promoted extensions pass `CHECKBOX_IN_PROJECT_EXTENSION` cleanly, and never backticking generic CLI commands/SHAs absent from --sources).
2. **<Check 2>**: Validation probe or safety boundary (never prescribe anaerobic threadlocker or metal torque on `ABS/ASA/PC` without explicit negation).
````

### Closed-World First-Pass Verification & Anti-Negative-Hallucination Rules (`Sections 3 & 4`)
1. **Keep Generic CLI Syntax, Candidate Hypotheticals & `[EXTERNAL SCIENCE]` Figures in Sections 1–2**: Outside `FIRST-PRINCIPLES-THEORY`, `homunculus_verify` audits prose backticked tokens (`[LITERAL_ID]`), hardware counts (`[COUNTED_ENTITY]`), and number+units (`[QUANTITY_UNIT]`) against `--sources`.
   - **Automatic `PROVENANCE_REF` & `Anchor:` Handling**: `(Source: `<source_path>#L<start>-L<end>`)` and fenced `Anchor:\n```text ... ``` ` blocks are verified automatically against disk.
   - **Memory Guardrail Capsules (`[MEMORY GUARDRAIL: <ID>]`)**: Summarize qualitative lessons from `seed_pack_path` using `[MEMORY GUARDRAIL: <ID>]`—never pass `*_Lessons_Learned.md` to `--sources` and never quote numbers from `Lessons_Learned` in Sections 3–4 unless those numbers also exist in `--sources`.
   - **Candidate Thread Hypotheticals vs. Baseline Repo Truth**: Evaluate hypothetical candidate numbers from `--thread-context` (e.g., *"what if we reduce `<d_base>` tube to `<d_cand>`?"*) inside Sections 1–2 Trade-Off Tables and dimensionless `[CALC]` ratios, while Section 3 cites baseline repository `--sources` (or `[CONTEXT ANALOGY]` + `[TBD: active_workspace_parameter]` when `project: "General"` has zero `--sources`).
2. **Zero Negative Hallucinations (`NEGATIVE_HALLUCINATION_OMISSION` & `FALSE_TBD_KNOWN_IN_SOURCE`)**:
   - **Never Drop User Constraints**: Address **every** `<num><unit>` and technical designator supplied in `--thread-context`, `subject`, and `impact_on` (`NEGATIVE_HALLUCINATION_OMISSION` fails closed if any user parameter is silently dodged).
   - **Honest `[TBD]` Only (Zero Lazy Abstentions)**: Emit `[TBD: <specific_missing_variable>]` when a parameter is genuinely unrecorded in `--sources` (and `[TBD: CONFLICT — <val_A> vs <val_B>]` when primary sources disagree), **never** invent pretraining values or borrow `ABS`/`ASA` settings onto `TPU`, and **never** emit `[TBD]` for a parameter already defined in `--sources` or `--thread-context` (`FALSE_TBD_KNOWN_IN_SOURCE` fails closed).
3. **Preserve Hazard/Prohibition Polarity & Never Cite Quarantined Dossier Zones**: Whenever citing within 5 lines of a source `[!WARNING]`, `[!CAUTION]`, or prohibition (`never`, `do not`, `prohibited`, `banned`, `[QUARANTINED — DO NOT CITE AS FACT]`), include an explicit hazard/negation word (`warning`, `caution`, `hazard`, `never`, `do not`, `avoid`, `damage`, `strip`, `crack`) in your claiming bullet (`WARNING_CONTEXT_CITATION`). Never cite lines inside `<!-- SESSION-HANDOFF:START/END -->`, `<!-- QUARANTINE-ZONE:START/END -->`, or `Open [TBD]` ledgers (`QUARANTINED_ZONE_CITATION`).

### Step 3: Single-Call Verification + In-Place Smart Whole-Word Naming (`teach_brief.py --verify --auto-slug --require-depth`)
Run **one** CLI command to create `<study_briefs_root>/README.md`, rename the file **in-place inside its existing parent directory**, enforce synthesis depth + Anti-Negative-Hallucination gates, verify all claims via `homunculus_verify`, and stamp `VRF-<12hex>` + `compartment` + the visible model-tier header badge (`[TIER: HYD // FAST]`, `[TIER: HYD // DEEP]`, `[TIER: NEON // DEEP]`, or `[TIER: CARB // DEEP]`):
```bash
python3 <HOMUNCULUS_ROOT>/skills/teach-me/scripts/teach_brief.py \
  --verify <path_to_written_brief.md> \
  --auto-slug \
  --require-depth \
  --model-tier <gemini-4-hydrogen-high|gemini-4-hydrogen-xhigh|gemini-4-neon-high|gemini-4-carbon-high> \
  [--compartment <private|public|cleanroom>] \
  [--thread-context "<verbatim_user_quotes_or_0600_path>"] \
  [--briefs-root <study_briefs_dir>] \
  [--memory-root <memory_dir>] \
  [--entity "<EntityName>"] \
  [--slug "<Concise_Custom_Slug>"] \
  [--sources <1_to_3_authoritative_source_files...>]
```
- If `--verify` reports a line error, patch **only** the offending lines via `edit_file` (never rewrite the entire file via `write_file`) and re-run `--verify`.

### Step 4: Return ONLY the Solid-Line Datasheet Card (`Single-Channel Completion — Zero Duplicate Output`)
Once `--verify` prints `[PASS]` and `TEACH-ME CHAT CARD TEMPLATE`, fill the `▸` / `↳` fields immediately from your context (**do not** re-read the verified brief file and **do not** run any post-verify `ls` or `git` shell commands). Emit the filled card **exactly once** as your final turn response and immediately stop calling tools (**never** call `send_message` to send the card and then repeat the card again in your final response text), **never** wrap the card in a ```` ```markdown ```` code fence, and output **nothing before or after the card**:

````markdown
`┏━━ 🎓 TEACH-ME // BRIEF+ ━━━ [DOMAIN: HYBRID] ━━ [TIER: HYD // DEEP] ━━┓`

▸ **CONCEPT & IMPACT**: <1–2 concise sentences explaining Subject X and its impact on Subject Y>
▸ **CONTEXT OVERLAPS**:
  ↳ [<file>:<lines>](file:///abs/path/to/file#Lstart-Lend) — <1-line verified project touchpoint>
  ↳ [<file>:<lines>](file:///abs/path/to/file#Lstart-Lend) — <1-line verified project touchpoint>
▸ **GUARDRAIL**: <1-line critical failure boundary or operational check>
▸ **STUDY BRIEF+**: [<Project>/<clean_filename.md>](file:///abs/path/to/brief.md)

`┗━━ 🔒 QUARANTINED: study_briefs/ (NON-CONSUMED) ━━━━━━━ [VRF-b3385dc0ccec] ━━┛`
````

---

## 2. Mode B — Standalone Scaffold, List, Clean-Rename, or Promote (`Explicit User Request Only`)

```bash
# Optional standalone CLI scaffold:
python3 <HOMUNCULUS_ROOT>/skills/teach-me/scripts/teach_brief.py \
  --init-brief --subject "<Subject X>" --impact-on "<Subject Y>" --domain <domain> --project "<Project>" --entity "<Entity>"

# List unpromoted/promoted briefs or clean-rename a legacy file:
python3 <HOMUNCULUS_ROOT>/skills/teach-me/scripts/teach_brief.py --list
python3 <HOMUNCULUS_ROOT>/skills/teach-me/scripts/teach_brief.py --rename-clean <path_to_brief.md>

# Promote transactionally into <memory_root>/ via homunculus.memory (requires --ack-external-refs on ALL targets when external_references is non-empty):
python3 <HOMUNCULUS_ROOT>/skills/teach-me/scripts/teach_brief.py \
  --promote <path_to_brief.md> --project "<ProjectName>" --target <project-extension|project-doc|lessons-learned|playbook|standards> [--ack-external-refs] --sources <sources...>
```
