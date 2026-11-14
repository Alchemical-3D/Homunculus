# Synergistic Skill Builder & Cleanup Reference Guide (`skill-architect`)

Detailed narrative walkthroughs, decision criteria, and configuration patterns paired with [`SKILL.md`](../SKILL.md).

---

## 1. Mode 1 Builder Walkthrough (`Create / Extend` Decision Tree)

When `audit_skill_hygiene.py --check-new "<name>: <description>"` runs before creating a module, triage its classification output as follows:

- **`ALREADY_IN_CORE_RULE (<rule>)`** (`rule body_coverage >= 65%`): The requested behavior is already active on every turn through `rules/{co-engineering-partner,verifiable-accuracy,data-and-credential-safety}.md`. Extend that rule surgically (only under `sudo:`) or bind a new CLI flag rather than spawning a redundant skill.
- **`EXTEND_EXISTING (<skill_or_addon>)`** (`skill overlap >= 45%` or `body_coverage >= 65%`): Add a new Procedure, Mode, or `references/*.md` guide inside that existing skill/add-on (or promote an existing `addons/<name>` module into `skills/<name>`) instead of creating a competing module.
- **`COMPOSITE_ALREADY_COVERED (<skill_A + skill_B>)`** (`union coverage >= 75%`): Orchestrate existing skills cleanly rather than writing a wrapper.
- **`CREATE_DELTA_SKILL` vs. `CREATE_SIDELOAD_ADDON`**:
  - Universal ready-to-use workflows belong in `skills/<new-skill>/SKILL.md`.
  - Modules needing user-specific calibration, external corpus gathering, or optional setup belong in `addons/<new-addon>/SKILL.md` so day-one startup remains lightweight and users activate them by copying `addons/<name>/` into `skills/<name>/`.

### Backbone Integration & Portability Checklist
1. **Pure-Stdlib Python (`scripts/*.py`)**: All internal scripts must run on Python 3.10+ stdlib only; optional third-party libraries require guarded `importlib.util.find_spec(...)` checks with a working stdlib fallback (`audit_skill_hygiene.py` and `audit_portability.py` enforce zero hardcoded OS paths via `<HOMUNCULUS_ROOT>` and `homunculus_paths.py`).
2. **Memory Containment (`MEMORY_SDK_V1`)**: `Ring 1` consumer skills and `Ring 2` add-ons must route all `<memory_root>/` reads/writes through [`scripts/memory_gateway.py`](../../../scripts/memory_gateway.py) (`context-pack --lenses auto`, `hydrate`, `staging-dir`, `promote-doc`, `record-lesson`, `record-playbook`, `queue-task`, `upsert-extension-slot`, `quarantine-note`) per [`Addon_Memory_Integration_Playbook.md`](../../../templates/community_sdk/Addon_Memory_Integration_Playbook.md).
3. **Truth Verification & Sandboxing**: Wire `verify_claims.py` (`VRF-<12hex>`) as the deterministic end-of-pass truth gate and `sandbox_runner.py` (`OS Dry-Run` / `[SANDBOX-PENDING]`) before marking Track-2 code changes complete. Defer derived `.svg` renders and `--sync-visuals` batches to `pre-commit-gate` (`X -> Y -> Z`).
4. **Delta-Only Prose**: Keep generic global-rule boilerplate out of `SKILL.md` (`1`-line links suffice) while keeping the `3` Foundation-First headings (`## 1. Pre-Flight Foundation Checks`, `## 2. Step-by-Step Execution Procedures`, `## 3. Stop & Escalation Conditions`), CLI syntax flags, and action-site negative guards intact. Register new commands in [`docs/Commands_and_Prompts_Reference.md`](../../../docs/Commands_and_Prompts_Reference.md).

---

## 2. Optional Module Lifecycle & Cross-OS Parity (`skills/` vs. `addons/`)

- **Zero Core Coupling**: Core startup (`sync_memory.py`, `verify_claims.py`, `build_adapters.py`) never assumes any specific `addons/<name>/` directory exists. Wrap tests for optional add-ons with `unittest.skipUnless((REPO_ROOT / "addons" / "<name>").is_dir(), ...)`.
- **Activation & Deactivation**: Move or copy `addons/<name>/` to `skills/<name>/` to activate (reverse to deactivate), then run:
  ```bash
  python3 <HOMUNCULUS_ROOT>/scripts/build_adapters.py --workspace <workspace_root> --client all --prefer-copy
  ```
- **Path & CLI Ergonomics**: Resolve `<memory_root>` in precedence `--memory-root` $\rightarrow$ `HOMUNCULUS_MEMORY_ROOT` $\rightarrow$ `.homunculus.json` (`memory_dir` via `homunculus_paths.resolve_workspace_config()`) $\rightarrow$ `<workspace_root>/memory`. Normalize Windows backslashes via `.replace("\\", "/")`, guard `os.path.relpath(src, dst)` with `except (OSError, ValueError):` for cross-drive Windows safety, and normalize enum flags via `s.strip().lower().replace("-", "_")`.
- **Framework vs. Consumer Priority**: Consumer repositories enforce the 4-Tier Governing Priority (`1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed`) without restricting consumer app packages; Homunculus's internal scripts stay 100% Python 3.10+ stdlib.

---

## 3. Mode 2 Cleanup Decision & Advisory Classification Matrix

Inspect flagged overlaps in a `30–80` line window before proposing edits (`Chesterton's Fence` — never auto-strip without permission, as cold-start `Blind` subagents depend on inline CLI anchors and action-site domain constraints):

| Advisory Tag | Diagnosis & Stewardship Action |
| :--- | :--- |
| **`[LOAD-BEARING DEFECT]`** | Broken links, missing foundation headings, missing rule `trigger: always_on` (`MISSING_RULE_TRIGGER_FRONTMATTER`), non-functional names (`NON_FUNCTIONAL_MODULE_NAME`), `DEV_JOURNAL_CROSS_BLEED`, `HARDCODED_USER_PATH_IN_SKILL`, `NON_STDLIB_SKILL_SCRIPT`, or `BLANKET_PY_SOURCE_BAN` / `UNSCOPED_LS_FIND_BAN`. Fix immediately. |
| **`[ALWAYS-ON RULE DUPLICATION]`** | Overlap between two `rules/*.md` files (`100%` turn tax). Deduplicate without losing accuracy guards. |
| **`[TURN-WASTE HAZARD]`** | Mid-task `--sync-visuals`/renders outside `pre-commit-gate`, ambiguous `./scripts/*.py` paths lacking `<HOMUNCULUS_ROOT>`, per-edit hook triggers, or unscoped directory crawls. |
| **`[KEEP IN SKILL / CHECK ALWAYS-ON RULE FOOTPRINT]`** | `always_on` rule delegates to a skill: keep procedural body in the skill and keep only the Turn-1 trigger + load-bearing safety boundary in the rule. |
| **`[KEEP — OPERATIONAL CLI / FLAG ANCHOR]`** | Shares phrasing with an `always_on` rule while pinning concrete CLI flags (`--fail-on-tbd`, `--strict-provenance`) or diagnostic tokens (`DIRTY_GIT_WORKTREE`). Keep inline so cold-start `Blind` subagents never skip flags. |
| **`[KEEP — ACTION-SITE DOMAIN INSTANTIATION]`** | Translates an abstract rule into domain-specific negative guards at the action site (`TPU` vs. `ABS/ASA`, fastener counts/modifiers) to prevent `Blind-Light` Qualitative Dodging. |
| **`[KEEP INLINE — PREVENTS POINTER-HOP TOKEN INVERSION]`** | Short `<= 140w` shared excerpt where replacing with a `#Heading` cross-skill pointer forces a `read_file` turn loading a `>= 3x` larger target file (`1,500–2,300` tokens). |
| **`[SUGGESTED TRIM — ALREADY IN CORE RULES]`** / **`[CANDIDATE MERGE / POINTER]`** | Pure generic rule repetition (zero unique CLI flags/domain instantiations) or `> 140w` cross-skill duplication where a pointer yields net token savings without harming `Blind`/`Visible` verification. Present concrete `path#Lstart-Lend` proposals and wait for user approval. |

### Escalating Auditor False Positives
Never weaken `Ring 0` validators (`audit_skill_hygiene.py`, `verify_claims.py`, `audit_portability.py`) in User Space. Report exact false positives and defer `Ring 0` updates to a **`sudo:`** session ([`ring0_sudo_protocol.md`](ring0_sudo_protocol.md)). Keep `DEV_JOURNAL_CROSS_BLEED = 0`.
