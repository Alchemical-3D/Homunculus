---
name: skill-architect
description: >-
  Use this skill whenever creating or extending a skill, rule, side-loaded
  add-on, or helper script (Mode 1: Synergistic Skill Builder), or when
  auditing existing skills, rules, add-ons, and scripts for unnecessary
  redundancy, overlapping triggers, bloated token footprints, turn-wasting
  patterns, or Homunculus compliance violations (Mode 2: Permission-Based
  Cleanup Protocol). Enforces 1. Accuracy & Truth -> 2. Efficiency -> 3.
  Data Safety -> 4. Speed, Chesterton's Fence, backbone synergy
  (Dual-Mode Memory, Truth Oracles, Subagent Swarms, and pre-commit-gate), and
  non-destructive, opt-in consolidation proposals via audit_skill_hygiene.py.
---

# Synergistic Skill Builder & Cleanup Protocol (`skill-architect`)

Governs skills (`skills/*/SKILL.md`), add-ons (`addons/*/SKILL.md`), rules (`rules/*.md`), and scripts (`scripts/*.py`) using [`scripts/audit_skill_hygiene.py`](scripts/audit_skill_hygiene.py). Full narrative walkthroughs live in [`references/cleanup_and_builder_walkthroughs.md`](references/cleanup_and_builder_walkthroughs.md).

**Priority (`1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed`)**: Never weaken verification gates, accuracy anchors, zero-pip stdlib constraints, or path portability to shave line counts.

---

## 1. Pre-Flight Foundation Checks

1. **Select Mode & Inspect Source (`Chesterton's Fence`)**: Choose **Mode 1 (`Create / Extend`)** or **Mode 2 (`Audit / Consolidate`)**. Read target `SKILL.md`, `references/*.md`, and `.py` files directly before judging behavior.
2. **Run Deterministic Inspector First**:
   ```bash
   # Mode 1:
   python3 <HOMUNCULUS_ROOT>/skills/skill-architect/scripts/audit_skill_hygiene.py \
     --check-new "<proposed_skill_name>: <1-2 sentence intent and triggers>"
   # Mode 2:
   python3 <HOMUNCULUS_ROOT>/skills/skill-architect/scripts/audit_skill_hygiene.py --audit --strict-structure
   # Stateless telemetry & CLI latency check:
   python3 <HOMUNCULUS_ROOT>/skills/skill-architect/scripts/audit_skill_hygiene.py --telemetry-pulse [--memory-root <memory_root>]
   ```
3. **Ask-Before-Heuristics, `SUBSYSTEM-INVARIANTS` & `Ring 0` Gate (`sudo:`)**:
   - Never add script regex heuristics to guess undocumented specs—emit `[TBD: <missing_spec>]` or use `ask_question`.
   - Inspect `<memory_root>/Projects/<Project>/<Project>_Lessons_Learned.md` (`Subsystem Rebuild & Invariant Matrix`) and `scripts/script_contracts.json` via `memory_gateway.py context-pack` (or `sync_memory.py --preflight`, updating `.cache/preflight_state.json`) so `Must-Keep Invariants` hold and zero `Retired Bloat` returns.
   - `Ring 0` (`rules/`, `scripts/`, `skills/{project-memory,claim-verification,engineering-sandbox,pre-commit-gate,skill-architect,subagent-orchestrator}`, `templates/{hooks,memory}`) is sealed `0444`/`0555` (`scripts/kernel_seal.json`). In User Space, unlock only target `Ring 1`/`2` modules via `python3 <HOMUNCULUS_ROOT>/scripts/homunculus_paths.py --unlock-scope <module>` (`--lock-scope <module>` on exit); load [`references/ring0_sudo_protocol.md`](references/ring0_sudo_protocol.md) **only** when prompted with **`sudo:`**.

---

## 2. Step-by-Step Execution Procedures

### Mode 1: Synergistic Skill Builder (`Create / Extend`)
1. **Overlap & Placement Gate**: Triage `--check-new` outcomes:
   - `ALREADY_IN_CORE_RULE (<rule>)` (`rule body_coverage >= 65%`): rely on existing `always_on` rule (`co-engineering-partner`, `verifiable-accuracy`, `data-and-credential-safety`).
   - `EXTEND_EXISTING (<skill_or_addon>)` (`skill overlap >= 45%` / `body_coverage >= 65%`): add Mode/Procedure or `references/*.md` there instead of spawning a duplicate.
   - `COMPOSITE_ALREADY_COVERED (<skill_A + skill_B>)` (`union coverage >= 75%`): orchestrate existing skills.
   - `CREATE_DELTA_SKILL` (`skills/`) vs. `CREATE_SIDELOAD_ADDON` (`addons/` for optional corpus/calibration setup, Zero-Install Drop-In copyable to `skills/`).
2. **Backbone Synergy & Zero-Pip Guardrails**:
   - **Stdlib & Portability**: Internal `.py` scripts must use 100% Python 3.10+ stdlib (optional third-party imports require `importlib.util.find_spec` + stdlib fallback) and `<HOMUNCULUS_ROOT>` / `homunculus_paths.py` (`0` hardcoded OS user paths).
   - **Memory Gateway (`MEMORY_SDK_V1`)**: `Ring 1/2` modules call [`scripts/memory_gateway.py`](../../scripts/memory_gateway.py) (`context-pack --lenses auto`, `hydrate`, `staging-dir`, `promote-doc`, `record-lesson`, `record-playbook`, `queue-task`, `upsert-extension-slot`, `quarantine-note`) per [`Addon_Memory_Integration_Playbook.md`](../../templates/community_sdk/Addon_Memory_Integration_Playbook.md); direct `import sync_memory` or raw `<memory_root>/{Projects,Tasks,Directory,Standards_and_Specs}/` writes fail (`[BYPASSED_MEMORY_GATEWAY]`).
   - **Oracles, Swarms & Deferrals**: Wire `verify_claims.py` (`VRF-<12hex>`), explicit Gemini 4 Hydrogen (`low`/`medium`/`high`/`xhigh`) / `carbon` (`[frontier]`) / Claude (`haiku`/`sonnet`/`opus`) tiers (plus grandfathered `'flash'`/`'pro'` bridges), `sandbox_runner.py` (`OS Dry-Run`, `[SANDBOX-PENDING]`), and defer `--sync-visuals` / diagrams to `pre-commit-gate` (`X -> Y -> Z`).
3. **Delta-Only Authoring & Required Structure**: Link to core rules instead of repeating boilerplate; keep `## 1. Pre-Flight Foundation Checks`, `## 2. Step-by-Step Execution Procedures` (`Verification Gates`), `## 3. Stop & Escalation Conditions`; log new triggers in [`docs/Commands_and_Prompts_Reference.md`](../../docs/Commands_and_Prompts_Reference.md).
4. **Verify**: Run `audit_skill_hygiene.py --audit --strict-structure --target-skill <skill_name>` and `audit_portability.py` (`0` errors/hazards).

### 2.1 Optional Module Lifecycle & Cross-OS Config Parity
- Keep `addons/<name>/` 100% decoupled from core scripts and adapters (`build_adapters.py`); guard optional add-on tests with `unittest.skipUnless((REPO_ROOT / "addons" / "<name>").is_dir(), ...)`.
- Activate by moving `addons/<name>/` $\rightarrow$ `skills/<name>/` (reverse to demote) and sync adapters (`AGENTS.md`, `CLAUDE.md`, `.cursor/rules/`, `.agents/skills/`):
  ```bash
  python3 <HOMUNCULUS_ROOT>/scripts/build_adapters.py --workspace <workspace_root> --client all --prefer-copy
  ```
- Resolve `<memory_root>` as `--memory-root` $\rightarrow$ `HOMUNCULUS_MEMORY_ROOT` $\rightarrow$ `.homunculus.json` (`homunculus_paths.resolve_workspace_config()`) $\rightarrow$ `<workspace_root>/memory`. Normalize paths with `.replace("\\", "/")`, guard `os.path.relpath` with `except (OSError, ValueError):` (Windows cross-drive safety), normalize `--client` enums (`s.strip().lower().replace("-", "_")`), and maintain consumer priority (`1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed`) while internal Homunculus `.py` scripts stay 100% stdlib.

### Mode 2: Permission-Based Cleanup Protocol (`Audit / Consolidate`)
1. Inspect flagged overlaps (`30–80` lines, `Chesterton's Fence`)—never auto-delete. Triage into:
   - `[LOAD-BEARING DEFECT]`: broken paths, `MISSING_RULE_TRIGGER_FRONTMATTER`, `NON_FUNCTIONAL_MODULE_NAME`, `DEV_JOURNAL_CROSS_BLEED`, `HARDCODED_USER_PATH_IN_SKILL`, `NON_STDLIB_SKILL_SCRIPT`, `BLANKET_PY_SOURCE_BAN`, `UNSCOPED_LS_FIND_BAN` $\rightarrow$ **Fix Required**.
   - `[ALWAYS-ON RULE DUPLICATION]` / `[TURN-WASTE HAZARD]` / `[KEEP IN SKILL / CHECK ALWAYS-ON RULE FOOTPRINT]` $\rightarrow$ deduplicate rules or trim rule-vs-skill prose cleanly.
   - `[KEEP — OPERATIONAL CLI / FLAG ANCHOR]` (`--fail-on-tbd`, `--strict-provenance`, `DIRTY_GIT_WORKTREE`), `[KEEP — ACTION-SITE DOMAIN INSTANTIATION]`, `[KEEP INLINE — PREVENTS POINTER-HOP TOKEN INVERSION]` (`<= 140w` vs `>= 3x` target) $\rightarrow$ **Protected** against `Blind` regressions.
   - `[SUGGESTED TRIM — ALREADY IN CORE RULES]` / `[CANDIDATE MERGE / POINTER]` (`> 140w`, verify `Blind`/`Visible` accuracy) $\rightarrow$ present `path#Lstart-Lend` proposals and wait for permission.
2. Never relax `Ring 0` validators (`audit_skill_hygiene.py`, `verify_claims.py`, `audit_portability.py`) in User Space—escalate false positives via **`sudo:`** (`DEV_JOURNAL_CROSS_BLEED = 0`).

---

## 3. Stop & Escalation Conditions

Halt and consult the user if: (1) trimming a `SKILL.md` would blind a cold-start `Blind-Light`/`Blind-Full` subagent to a safety/TBD constraint (`Accuracy & Truth > Efficiency`), (2) a script needs non-stdlib/OS-specific tooling without a pure-stdlib fallback, (3) an unreferenced file may have external callers (`[ORPHAN CANDIDATE — CONFIRM EXTERNAL USAGE]`), or (4) `audit_skill_hygiene.py --strict-structure` exits `0` on synthetic `OS Dry-Run (+faults)` faults.
