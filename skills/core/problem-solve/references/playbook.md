# `/problem-solve` — Reference Playbook & Templates

> Loaded on-demand at Phase 0. Companion to [`SKILL.md`](../SKILL.md) and [`scripts/problem_solve.py`](../scripts/problem_solve.py).

---

## 1. Masking Patterns (Disqualifying Surface Fixes)
Governing test: **Does the change alter the code where the defect originates, or only where it is observed?** Observed-site-only fixes are masking unless declared as `SHIM(<slug>): <exit condition>`.

1. **Suppression:** `# noqa`, `# type: ignore`, `@ts-ignore`, `@ts-expect-error`, `eslint-disable`, `pylint: disable`, `#[allow(...)]`, `//nolint`, widening types to `any`/`object`.
2. **Swallowing:** `except: pass`, `except Exception: log(...)`, empty `catch {}`, `|| true`, `set +e`, returning silent `None`/defaults on failure.
3. **Timing & Retry Hacks:** `time.sleep`, `asyncio.sleep`, arbitrary timeout inflation, retry loops around deterministic bugs or races.
4. **Symptom-Site Guards:** Null/empty checks at the crash site when bad data originates upstream; special-casing only the bug-report input.
5. **Test Erosion:** `@unittest.skip`, `@pytest.mark.skip`, `xfail`, loosening assertions, or mocking away the defective unit.
6. **Dependency/Env Dodges:** Unexplained version pins or machine-specific flags that hide the bug.
7. **Process Dodges:** Deferring validation downstream, feature-flagging broken paths off with no exit plan, or `TODO`/`FIXME` in place of a fix.

### Declared `SHIM` Exception Path
Allowed **only** when the root cause is genuinely external/unreachable (third-party library, OS kernel, upstream API):
- Label the option `SHIM` with proof the root is unreachable.
- Add a single marker comment at the site: `SHIM(<slug>): <exit condition>`.
- Record the upstream issue/link and removal condition in `decision_record.md` and propose logging it in `Tasks/<Entity>_Tasks.md`.

---

## 2. Discovery Ledger ("The Road") & Crack Triage
Maintain `<run_dir>/ledger.md` from Phase 1 onward. Never silently fix out-of-scope cracks and never omit findings.

- **Entry Types:** `Crack` (`file:line`), `Dead end` (disproven hypothesis + why), `Surprise` (broken mental model), `Missed error` (same-window defect), `Context` (verified system behavior).
- **Format:** `- [Type] <one-line finding> — <file:line or cmd> [CONFIRMED|INFERRED|VERIFY] | Why: <one line>`
- **Crack Triage (Phase 4/5):**
  - **Blocking:** Undermines the fix or verification → must be resolved before live apply (user decides).
  - **Same-class:** Another instance of this defect class → joins the sibling sweep.
  - **Independent:** Separate issue (`critical` / `high` / `medium` / `low`) → propose logging to `Tasks/<Entity>_Tasks.md`. If **3+ open cracks** share the same Layer or Defect Class, flag a **Systemic Finding**.

---

## 3. Problem Statement & Binding Tension (Phase 1)
```markdown
## Problem Statement
- **Symptom:** <expected vs. actual>
- **Reproduction:** `<cmd or test>` [CONFIRMED]
- **Binding Tension:**
  - *Broken without fix:* <concrete failure>
  - *Foundation at risk (`SUBSYSTEM-INVARIANTS`):* <invariants/contracts that must hold>
- **Introduced:** <commit/date or unknown>
- **Causal Chain:**
  1. <symptom> [CONFIRMED] `file:line`
  2. <origin root> [CONFIRMED|INFERRED] `file:line`
- **Root Layer:** data | logic | contract | architecture | environment | tooling
- **Defect Class:** <class name or isolated>
- **Detection Gap:** <why existing tests/validators missed it>
```

---

## 4. Option Block & 9-Dimension Blast Radius (Phases 2–4)
```markdown
### Option <A|B|C|S1|SHIM> — <short name>
- **Role:** root-site | class-eliminator | structural | synthesis | SHIM
- **Root Link Addressed:** <causal chain link + mechanism>
- **Foundation Check:** <impact on SUBSYSTEM-INVARIANTS>
- **Existing-System Regression Check:** `0 regressions` | `[REGRESSION ALERT — REQUIRES EXPRESS USER PERMISSION: <exact system/test impacted>]`
- **Pillar Gate (Lexicographic):**
  | Pillar | Score (`✓/=/~/✗`) | Reasoning | Evidence |
  | :--- | :---: | :--- | :--- |
  | Truth & Accuracy | | | `[CONFIRMED/INFERRED/VERIFY]` |
  | Efficiency | | | |
  | Data Safety | | | |
  | Speed | | | |
- **Masking Check:** origin site? yes/no · `--audit-diff`: clean | <hits>
- **Sibling Coverage:** all | partial (<which>) | reported only
- **Forward Fit:** foundation | neutral | friction (vs. Gate 1 roadmap)
- **Strongest Argument Against:** <honest steelman objection>

── Blast Radius (Phase 4) ──
- Direct / Indirect / Latent: <file:line> `[CONFIRMED|INFERRED|VERIFY]`
- Contracts / Data / Security / Runtime / Cost / Tests / Tooling
- Rollback: two-way | one-way — <why> | Size: contained | moderate | wide
```

---

## 5. Graduated Decision Record Header (`FTS5-Indexed`)
When writing `decision_record.md` for `--verify --publish-to-memory`, include frontmatter (`project`, `entity`, `compartment`, `vrf_receipt: "UNVERIFIED"`) and a structured `###` heading so `homunculus_memory` indexes it natively under FTS5 + archetype gravity:
```markdown
### `PS-YYYYMMDD` [active] [TRADE-OFF] — <Concise Problem Title>
- **Chosen:** `S1` (`SBX-...`, `VRF-...`) | **Regressions:** `0`
- **Root Cause & Binding Tension:** ...
- **Why Losing Angles Were Retired:** ...
```

---

## 6. Solid-Line Gate & Decision Card Format
Emit at **Gate 1**, **Gate 2**, and **Gate 3** as live Markdown (never wrap in ```` ```markdown ```` fences):

`┏━━ 🔬 PROBLEM-SOLVE // PHASE <N> ━━ [<PROJECT>] ━━ [<PARALLEL|SERIAL>] ━━┓`

▸ **STATUS**: <1-line summary of confirmed root cause / angles / hardened synthesis>
▸ **REGRESSION / FOUNDATION CHECK**: <`0 regressions` | `[REGRESSION ALERT — REQUIRES EXPRESS USER PERMISSION]`>
▸ **EMPIRICAL RECEIPTS**: <`SBX-...` / `VRF-...` / masking audit status>
▸ **ROAD SO FAR**: Cracks: <n> · Dead ends: <n> · Surprises: <n>
▸ **HARVEST (GATE 3)**: Graduate `Decisions/<Project>/<slug>.md` + <lesson/task proposals>
▸ **DECISION NEEDED**: <exact concise question for the user>

`┗━━ 🔒 SCRATCH: problem_solve/<Project>/ → 🧠 LIVE: Projects/<Project>/Decisions/ ━━ [GATE <1|2|3>] ━━┛`

---

## 7. Optional Local-Sidecar Offload Map (`Non-Gating`)
Use opportunistically **only** when a local read/review sidecar (e.g., Apprentice) is already online in the session; fall back transparently to native tools otherwise:

| Phase | Optional Sidecar Acceleration | Native Standalone Fallback |
| :--- | :--- | :--- |
| **Phase 1 — Area Inspection** | `apprentice_read(tasks=[<= 2 sync])` / 0-GPU `extract` on `>= 4 KB` files | `read_file` / `subagent-orchestrator` |
| **Phase 3 — Failure Triage** | 0-GPU `sieve` on `> 4 KB` sandbox `stderr.log` / `stdout.log` | Targeted `read_file` slices |
| **Phase 4 — Sibling Sweep** | 0-GPU `extract` / batched local reads across sibling files | `rg` / `read_file` |
| **Phase 5 — Hardening Review** | `apprentice_review(focus="gpu", async_job=True)` alongside CoW sandbox | `homunculus_sandbox` + `homunculus_audit` + manual diff review |
