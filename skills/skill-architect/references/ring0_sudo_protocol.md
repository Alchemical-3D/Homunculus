# Ring-0 Sudo Privilege Escalation & Kernel Stewardship Protocol (`sudo:`)

> [!IMPORTANT]
> **On-Demand Privileged Runbook (`Activated Strictly by User Prompt Starting With "sudo:"`)**
> Governed by **`1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed`**.
> Never activate this protocol during routine User-Space work on `Ring 1` consumer skills (`teach-me`, `doc-and-card-studio`, `visual-studio`, or custom consumer skills) or `Ring 2` add-ons (`addons/*`). When an extension needs memory capabilities not yet exposed by [`scripts/memory_gateway.py`](../../../scripts/memory_gateway.py), queue a `[KERNEL-RFC]` task via `memory_gateway.py queue-task` and wait for a dedicated `sudo:` session.

---

## 1. Pre-Flight Foundation Checks & Active Steward Banner

Whenever the user begins a prompt with **`sudo:`**:

1. **Emit the Mandatory Mode Banner**:
   Start every response while a `Ring 0` or memory-governance lease is open with:
   ```markdown
   ### 🔐 [SUDO // RING-0 STEWARD]
   ```
   Drop the banner immediately once `Ring 0` and memory governance are re-sealed (`0444`).
2. **Verify Zero Cross-Ring Splash Exposure (`[SPLASH_EXPOSURE_BLOCKED]`)**:
   - Confirm zero `Ring 1` consumer skills are unlocked and `git status --porcelain -- skills addons templates/community_sdk templates/diagrams` has zero uncommitted `Ring 1/2` edits.
   - Never combine `Ring 0` kernel mutations and `Ring 1/2` feature edits in the same open lease.
3. **Run Mandatory Preflight & `SUBSYSTEM-INVARIANTS` Inspection**:
   ```bash
   python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
     --memory-root <memory_root> --project <Project> --preflight <target_script.py>
   ```
   Read the module's `Must-Keep Invariants` and `Retired Bloat / Anti-Patterns` inside `<memory_root>/Projects/<Project>/<Project>_Lessons_Learned.md` before proposing any edit.

---

## 2. Six Privileged Infrastructure Mechanics (`Ring-0 Steward Scope`)

All six deep infrastructure operations below are forbidden in User Space and execute exclusively under `sudo:`:

### Mechanic 1 — `Ring 0` Kernel Code, Rule & Template Upgrades (`scripts/kernel_seal.json`)
1. **Present the 3-Part Core Change Advisory Gate First**:
   - **(1) Chesterton's Fence & `SUBSYSTEM-INVARIANTS` Citation**: Why the existing `Ring 0` code/rule exists and which invariants must remain intact.
   - **(2) Options Matrix**: Compare `(a) Ask User / [TBD]` vs. `(b) memory_gateway.py Extension Slot` vs. `(c) Workspace .json Config` vs. `(d) Ring 0 Kernel Edit`.
   - **(3) Benefits, Repercussions & Invariant Delta**: Quantify token/byte impact (`AGENTS.md <= 22,500 B`), latency impact, and false-positive blast radius.
2. **Acquire Scoped Per-File Lease (Blanket `--unlock-core` Is Retired)**:
   - **Workstation `tty_turnkey` Policy** (`~/.config/homunculus/sudo_policy.json` locked `0444`): AI subshells cannot unlock `Ring 0` (`[HUMAN_TERMINAL_REQUIRED]`). Provide the exact one-liner for the user to run in their interactive terminal:
     ```bash
     h-sudo unlock --files <ring0_rel_path1> [<ring0_rel_path2>] --reason "<approved reason>"
     ```
   - **Remote Web-Only Sessions (`Burn-on-Use Turnkeys` — `R0-TM-04` / `R0-TM-03`)**: Enroll single-use `scrypt`/`pbkdf2_hmac` codes ahead of time from a physical terminal (`homunculus_paths.py --enroll-remote-turnkeys 8 --turnkey-ttl-minutes 45` $\rightarrow$ `0600` `sudo_turnkeys.json`), **strictly before** enabling `--protect-builtin-ring1`. When working remotely under `sudo:`, supply one code via `--remote-turnkey HMK-XXXX-XXXX-XXXX` (burns atomically on first redemption; blocked inside sandboxes).
   - **Clean-Room Default `scoped_lease` Policy**: After user confirmation in the `sudo:` turn, run:
     ```bash
     python3 <HOMUNCULUS_ROOT>/scripts/homunculus_paths.py \
       --homunculus-root <HOMUNCULUS_ROOT> \
       --sudo-unlock --files <ring0_rel_path1> --reason "<approved reason>"
     ```
3. **Sandbox, Sync Maps & Re-Seal**:
   - Sync AST navigation maps (`homunculus_paths.py --sync-maps`), update [`scripts/script_contracts.json`](../../../scripts/script_contracts.json) if CLI flags or invariants changed, and pass an isolated CoW `OS Dry-Run (+faults)` gate via [`sandbox_runner.py`](../../engineering-sandbox/scripts/sandbox_runner.py).
   - Re-seal `Ring 0` (`0444`/`0555` + `scripts/kernel_seal.json` `0444` + close `.cache/sudo_lease.json`) via `h-sudo seal --reason "..."` (or `--sudo-seal --reason "..."`). Git pre-commit hooks block any commit while `.cache/sudo_lease.json` remains open (`[OPEN_SUDO_LEASE_COMMIT_BLOCKED]`).

### Mechanic 2 — Protected Memory Governance Surfaces (`Directory/governance_seal.json`)
- Governs `<memory_root>/AGENTS.md` (`<= 180` words / `<= 2,200 B`), `Profile/Decision_Profile.md` (`<= 60` lines), `Standards_and_Specs/*.md`, and `Projects/*/Archive/*_Lessons_Archive.md`.
- Present a 3-Part Governance Advisory, unlock (`h-sudo unlock-memory` or `sync_memory.py --unlock-memory-rules`), apply the edit, verify `sync_memory.py --audit`, and re-seal (`h-sudo seal-memory --reason "..."` or `sync_memory.py --seal-governance --user-confirmed --reason "..."`).

### Mechanic 3 — `TIER0` Constitutional Laws, `TIER1` Invariant Removal & `TIER5` Retirement
- Promoting/demoting `TIER0` (`4.0x`), removing or narrowing a `SUBSYSTEM-INVARIANTS` clause (`TIER1`, `5.0x`), or retiring obsolete scaffolding to `TIER5` (`0.0x` with mandatory `Retirement Provenance`) requires explicit user sign-off under `sudo:` (`--set-tier <ID> TIER5 --user-confirmed --reason "<Why + Active Replacement>"`) followed by `--seal-governance`.

### Mechanic 4 — Truth Oracle & Hygiene Auditor Calibration
- Never weaken or edit [`verify_claims.py`](../../claim-verification/scripts/verify_claims.py), [`audit_skill_hygiene.py`](../scripts/audit_skill_hygiene.py), [`audit_portability.py`](../../../scripts/audit_portability.py), [`audit_data_boundary.py`](../../../scripts/audit_data_boundary.py), or [`sandbox_runner.py`](../../engineering-sandbox/scripts/sandbox_runner.py) during a User-Space feature task to silence a failure.
- Under `sudo:`, prove any suspected false positive with a minimal reproduction case AND pair the calibration fix with an adversarial `+faults` injection proving the validator still fails closed on genuine violations.

### Mechanic 5 — Declarative Compartment Firewall Policy (`homunculus_safety.json`)
- Modifying compartment tiers (`private`, `public`, `cleanroom`), Git remote/author email locks, or clean-room SHA-256 digests requires `sudo:` confirmation, `audit_data_boundary.py --worktree` verification, and re-locking `homunculus_safety.json` to `0444`.

### Mechanic 6 — Global Client Adapters, Git Hooks & Workstation Sudo Policy
- Modifying [`templates/hooks/`](../../../templates/hooks/), [`build_adapters.py`](../../../scripts/build_adapters.py), or workstation policy (`homunculus_paths.py --set-sudo-policy <scoped_lease|tty_turnkey>`) executes strictly under `sudo:` followed by `build_adapters.py --build-repo-adapters` and `test_adapters.py` verification.

---

## 3. Stop & Escalation Conditions

- **`[HUMAN_TERMINAL_REQUIRED]`**: Never attempt PTY/expect workarounds or `$HOME` spoofing when `tty_turnkey` blocks a subshell—pause and ask the human engineer to execute `h-sudo` in their terminal.
- **`[KERNEL_TAMPER_BLOCKED]`**: Halt immediately if `verify_kernel_seal` reports unauthorized `chmod` or SHA-256 drift outside `.cache/sudo_lease.json`; inspect `git diff` with the user before restoring or re-sealing.
