---
name: engineering-sandbox
description: Use this skill whenever validating scripts, parsers, validators, data-mutating code, rules, skills, or multi-file repository workflows in an isolated sandbox before marking work complete. Orchestrates Cross-OS Copy-on-Write OS Dry-Run benches alongside Blind-Light (Hydrogen-Low/Med / Sonnet), Blind-Full (Hydrogen-XHigh / Neon / Carbon / Opus), Visible-Light (Hydrogen-Med/High / Sonnet), Visible-Full (Hydrogen-XHigh / Neon / Carbon / Opus), Compare-Light, and Compare-Full subagent frames with model/effort telemetry, optional +faults adversarial injection, and token-lean diagnostics.
---

# Engineering Sandbox & Adversarial Fault Bench (`engineering-sandbox`)

This skill governs isolated verification of Track-2 deliverables (parsers, validators, data-mutating scripts, rules, and skills) via [`sandbox_runner.py`](scripts/sandbox_runner.py) under **`1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed`**.

---

## 1. Pre-Flight Foundation Checks

1. **Track 1 vs. Track 2 Classification**:
   - **Track 1 (Exempt)**: Read-only research scouts and read-only CLI telemetry runs launch immediately without sandbox gating.
   - **Track 2 (Mandatory Sandbox Gate)**: Any new or modified validator, parser, data-mutating script, rule, or skill must pass a sandbox gate before promotion from `[SANDBOX-PENDING]` to `[SOLVED]`.
2. **Cross-OS Isolation Backend Detection (`Windows, macOS & Linux`)**:
   - **Linux (`bwrap` + CoW)**: `bwrap` (`Bubblewrap`) read-only rootfs bind + Btrfs/XFS `--reflink=auto` Copy-on-Write scratch workspace + `--unshare-all --new-session --clearenv --tmpfs <HOME>` (offline by default; pass `--allow-net` or spec `"allow_net": true` for `--share-net`) + allowlisted environment + pre/post host SHA-256 verification. Falls back cleanly to isolated temp CoW containment when nested user namespaces are unavailable.
   - **macOS (APFS CoW)**: APFS `cp -c` Copy-on-Write clone (or isolated temp clone) inside an isolated temporary workspace + `HOME`/`TMPDIR` redirection + pre/post host SHA-256 verification.
   - **Windows / Fallback POSIX (Isolated Tempfile Workspace)**: Isolated `tempfile` workspace tree clone + environment containment + pre/post host SHA-256 verification (`Live Host Mutations: 0`).
3. **Manual Subagent Sandbox Trigger Gate**:
   - Run deterministic `OS Dry-Run` (`--mode dry-run`) automatically or on request, but **ask user permission** before launching multi-turn `Blind`, `Visible`, or `Compare` subagent frames to avoid premature token burn while edits are still in flight.

---

## 2. Step-Level Verification Gates (`sandbox_runner.py` CLI)

### Gate 0 — Pre-Sandbox `Directory/` & `AUTO-TREE` Freshness (`--prepare`)
`sandbox_runner.py` automatically runs the `~1.7ms` structural freshness guard (`homunculus_paths.ensure_directory_fresh`) *before* taking `host_pre` SHA-256 baselines (`Live Host Mutations: 0`). Before spawning multi-turn `Blind`, `Visible`, or `Compare-*` subagent frames after uncommitted mid-session file creations/renames, run:

```bash
python3 <HOMUNCULUS_ROOT>/skills/engineering-sandbox/scripts/sandbox_runner.py --prepare --target-dir .
```

### Gate 1 — Deterministic OS Dry-Run + Adversarial `+faults` Injection
Execute positive controls (`--cmd` or `--spec` `controls`) and adversarial fault-injection cases (`--fault-case "<setup> :: <validator>"` or `--spec` `faults` + `--faults`) inside an isolated CoW workspace (network isolated by default via `--unshare-all`; pass `--allow-net` or `"allow_net": true` in `--spec` only when required):

```bash
python3 <HOMUNCULUS_ROOT>/skills/engineering-sandbox/scripts/sandbox_runner.py \
  --mode dry-run \
  --target-dir . \
  --spec /path/to/sandbox_spec.json \
  --faults
```

### Gate 2 — Subagent Sandbox Frames (`Blind`, `Visible`, `Compare`)
When the user approves a subagent sandbox frame (`Blind-Light`, `Blind-Full`, `Visible-Light`, `Visible-Full`, `Compare-Light`, `Compare-Full`), pass `Workspace: 'branch'` and route onto Gemini 4 Hydrogen tiers (`gemini-4-hydrogen-low` canary / `-medium` CI for `Blind-Light`; `gemini-4-hydrogen-medium|high` for `Visible-Light` / `Compare-Light`; `gemini-4-hydrogen-xhigh` as `*-Full` base; `gemini-4-neon-high` / `gemini-4-carbon-high` on explicit `[neon]`/`[carbon]`/`[frontier]` escalation; Claude `sonnet`/`opus`; tag `--model-id` and `--effort` on `sandbox_runner.py`, keep `Model: 'inherit'` banned under Frontier coordinators (`Neon`/`Carbon`/`Argon`/`Opus`), never use `'flash'` or auto-select `gemini-pro-orchestrator*`, never mix `Blind` and `Visible` on a shared `swarm` board, and use `agy -p --model ...` or `invoke_subagent(TypeName="self")` / `define_subagent(EnableMCPTools=True)` when arms require lazy MCP tools or `PreInvocation` hooks since `swarm` omits both):

```bash
python3 <HOMUNCULUS_ROOT>/skills/engineering-sandbox/scripts/sandbox_runner.py \
  --mode blind-light \
  --target-dir . \
  --spec /path/to/sandbox_spec.json \
  --faults \
  --keep-overlay
```

### Gate 3 — Verify `SBX-<timestamp>-<hash>` Receipt, Zero Host Mutation & Post-Sandbox Lesson Logging
Confirm the diagnostic summary reports:
- `Status: PASS`
- `Controls: N/N passed`
- `+faults: M/M caught` (when validating a checker/validator)
- `Live Host Mutations: 0`
- Valid `SBX-<timestamp>-<8hex>` receipt and forensic bundle (`report.json`, `mutations.diff`, `stdout.log`, `stderr.log`).
- **Mandatory Post-Sandbox Lesson & Invariant Sync**: Whenever a sandbox run, `+faults` probe, or `Compare-*` subagent autopsy uncovers a root-cause defect, false positive, or retired anti-pattern, record it immediately in `<memory_root>/Projects/<Project>/<Project>_Lessons_Learned.md` via `sync_memory.py --project <Project> --add-lesson` (updating `SUBSYSTEM-INVARIANTS` when a module invariant or retired bloat item changes) before promoting the task to `[SOLVED]`.

---

## 3. Stop & Escalation Conditions

- **`[HOST MUTATION DETECTED — CRITICAL FAIL]`**: If `sandbox_runner.py` detects any pre- vs. post-run SHA-256 drift in the live workspace, halt immediately and inspect the offending command.
- **Uncaught Fault (`FAULT_ESCAPED`)**: If a validator exits `0` on an injected `+faults` case (or catches the wrong error code), halt and fix the validator's detection logic before promoting to `[SOLVED]`.
