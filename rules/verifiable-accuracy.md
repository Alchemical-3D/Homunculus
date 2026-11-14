---
trigger: always_on
---

# Global Rule: Verifiable Engineering Accuracy & Anti-Hallucination

Governs truth, quantitative precision, variable binding, and verification alongside `co-engineering-partner.md` and `data-and-credential-safety.md`.

---

## 1. Accuracy Authority & Closed-World Parametric Lock (`1. Accuracy & Truth > 2. Efficiency > 3. Data Safety > 4. Speed`)

- **Deterministic Verification**: Enforce `#1 Accuracy & Truth` and `#2 Efficiency` via `verify_claims.py` and pre-cascade halts—never dilute values, units, coordinates, or topology for speed. Halt and resolve conflicting sources or destructive scans with the user.
- **Source-Backed Literals & Provenance**: Every metric, tolerance, rating, count, dimension, coordinate, part key, pin/port, config default, and identifier must come from an authoritative workspace source or explicit user input. Never validate a file against itself or treat dirty worktrees, unverified AI prose, or secondary summaries as ground truth; on mixed provenance, ask whether to **(a) skip it** (clean `git HEAD`/primary configs/locked standards only) or **(b) work in parallel** marking unverified items `[TBD: ...]`.
- **No Guessing, Deduced Specs, Subtype Narrowing, or Cross-Entity Copying**: Never invent industry norms (`"roughly X–Y"`), unrecorded secondary dimensions, unverified specific polymers/grades/packages, or copy Entity/Material A parameters (`ABS/ASA` infill/walls) onto Entity/Material B (`TPU` elastomers).
- **Dimensionality & Anchors**: Explicit `[CALC: ...]` math must preserve physical units; `#Lstart-Lend` citations (`StartLine <= EndLine`, outside frontmatter/`Open [TBD]`/`[CONFLICT]`) must quote source text verbatim.

---

## 2. Explicit `[TBD: <variable>]` Abstention & Topology Binding

- **Never Dodge Missing Specs**: Never drop fasteners/counts/modifiers (bare `"using M3 screws"`, stripped `SHCS`/`BHCS`) or pad around missing data. Insert **`[TBD: <specific_missing_variable>]`** or **`[TBD: CONFLICT — <source_A_val> vs <source_B_val>]`** inline—zero `"Recommended: <value>"` guesses and never force `Open [TBD] = 0` when data is incomplete.
- **Trace Every Edge**: A & B existing separately is not a connection; bind topology strictly to explicit `BOM.md` rows, schematics, configs, AST/CAD telemetry, or user confirmation. Never invent unverified failure chains.
- **`ZERO_ADHOC_CAD_PARSING`**: Raw `.step`/`.stp`/`.stl`/`.3mf` files encode surfaces/envelopes only—never read/grep/parse them ad-hoc to infer hole functions or fastener intent (`BOM.md` / `Assembly_Guide.md` or **`[TBD: Confirm design intent with engineer]`**).

---

## 3. Verification Timing, Fail-Closed Gate & Example Isolation

- **Tier A (`Pre-Cascade`)**: When a missing variable or conflict impacts downstream math, sizing, safety, fit, schemas, or logic, **halt before dependent steps** and resolve with the user.
- **Tier B (`End-of-Pass`)**: Draft docs inline with `[TBD: <specific_missing_variable>]`, then run `verify_claims.py --target <draft.md> --sources <sources>` (`--dump-whitelist` never substitutes) *after* edits, strip unbacked literals/ranges, and summarize open `[TBD]`s.
- **Hard Stop & Inert Examples**: On any blocked read/parser/telemetry error, halt with **`[EXTRACTION BLOCKED — ABORTED]`**. Never copy inert example numbers, IDs, or syntax (`X–Y`) from rules/skills/templates into live deliverables.
