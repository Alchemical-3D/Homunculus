---
name: engineering-sandbox
description: Cross-OS Copy-on-Write isolated validation bench for testing scripts, validators, parsers, and repository workflows without mutating host files.
---

# Engineering Sandbox (`homunculus_sandbox`)

Use before finalizing changes to data-mutating scripts, validators, parsers, hooks, or multi-file workflows.

## 1. Isolation Tiers (Auto-Selected by OS)
- **Linux:** `bwrap` namespaces + Copy-on-Write (`--reflink=auto`)
- **macOS:** APFS Copy-on-Write (`cp -c`)
- **Windows / Fallback:** Isolated temporary copy + pre/post host SHA-256 verification (`Live Host Mutations: 0`)

## 2. Execution Workflow
- **Check Backend:** `homunculus_sandbox(mode="status")`
- **Isolated Dry-Run:** `homunculus_sandbox(mode="dry_run", target_dir="<dir>", command=["python3", "-B", "-m", "unittest", ...])`
- **CLI Equivalent:** `python3 -m homunculus sandbox dry-run --target-dir <dir> --cmd python3 -B -m unittest`
- Pair validator/guard changes with an adversarial fault test proving the validator still **fails closed** on genuine violations.
- On failure bundles `> 4 KB` (`stderr.log`, `mutations.diff`, `report.json`, or spilled audit JSON bundles), pre-triage with targeted log-sieve or scoped JSON extraction before reading full raw logs into context.
- When multi-frame `Blind` / `Visible` / `Compare` subagent evaluations are needed, park at `[SANDBOX-PENDING]` and confirm scope with the user before spawning branches.
- **Post-Sandbox Lesson Sync & Stop Gates:** Log newly discovered root-cause defects or anti-patterns via `homunculus_memory(action="add")` before marking a task `[SOLVED]`. Halt immediately on `[HOST MUTATION DETECTED — CRITICAL FAIL]` (live workspace SHA-256 drift) or `FAULT_ESCAPED` (validator exits `0` or catches the wrong code on an injected `+faults` probe).
