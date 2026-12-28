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
- **CLI Fallback (if tool unavailable; `--cmd` must be last):** `PYTHONPATH=<installed_root> python3 -B -m homunculus sandbox dry-run --target-dir <dir> --cmd python3 -B -m unittest`
- **Adversarial Fail-Closed Fault Tests:** Pair validator/guard changes with negative fault assertions inside `--cmd` (proving the validator exits non-zero with the expected violation signature on injected defects). For multi-overlay fault injection with no-op/crash detection, invoke `PYTHONPATH=<installed_root> python3 -B -m homunculus.sandbox.cli_runner --mode dry-run --target-dir <dir> --spec <spec.json>` (or `--fault-case "<setup> :: <validator> @@ <token>"`).
- On failure bundles `> 4 KB` (`stderr.log`, `mutations.diff`, `report.json`, or spilled audit JSON bundles), pre-triage with targeted log-sieve or scoped JSON extraction before reading full raw logs into context.
- **Stop Gates:** Halt immediately on `Live Host Mutations: > 0` (live workspace SHA-256 drift) or any fault-taxonomy failure (`FAIL_OPEN_DEFECT`, `WRONG_FAULT_SIGNATURE`, `VALIDATOR_CRASH`, `FAULT_SETUP_NOOP`, `FAULT_SETUP_ERROR`).
