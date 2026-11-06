# Engineering Sandbox Frame Playbooks (`OS Dry-Run`, `Blind`, `Visible`, `Compare`)

## 1. Frame Selection Matrix

| Frame Mode | CLI `--mode` | Model Tier | Context Visibility | Primary Use Case |
| :--- | :--- | :--- | :--- | :--- |
| **OS Dry-Run** | `dry-run` | Deterministic CLI (`0` LLM tokens) | Isolated CoW Workspace | Fast unit test, CLI parser, and `+faults` validator verification. |
| **Blind-Light** | `blind-light` | `'flash'` / `'sonnet'` | Clean-room prompt + target files only (no chat history) | Testing whether a skill or rule prevents hallucinations on a fresh worker. |
| **Blind-Full** | `blind-full` | `'pro'` / `'opus'` | Clean-room prompt + target files only | Deep multi-file synthesis or complex skill audit without conversational bias. |
| **Visible-Light** | `visible-light` | `'flash'` / `'sonnet'` | Full task context + isolated CoW workspace | End-to-end workflow execution check before applying changes to live repo. |
| **Visible-Full** | `visible-full` | `'pro'` / `'opus'` | Full task context + isolated CoW workspace | High-risk cross-repository refactor or architecture migration dry-run. |
| **Compare-Light / Full** | `compare-light` / `compare-full` | Paired `'flash'` or `'pro'` | Arm A (Baseline) vs. Arm B (Candidate) | A/B differential benchmarking of skill/rule revisions on token count and accuracy. |

---

## 2. Adversarial `+faults` Specification Schema (`sandbox_spec.json`)

Every validator or audit script must be tested with both positive `controls` and negative `faults`:

```json
{
  "name": "phase_validator_gate",
  "controls": [
    {
      "id": "ctrl_clean_pass",
      "cmd": "python3 <HOMUNCULUS_ROOT>/scripts/audit_portability.py --root .",
      "expect_exit": 0,
      "expect_output_contains": "[PASS]"
    }
  ],
  "faults": [
    {
      "id": "fault_injected_violation",
      "setup_cmd": "printf 'import yaml\\n' > .sbx_fault_tmp.py",
      "validator_cmd": "python3 <HOMUNCULUS_ROOT>/scripts/audit_portability.py --root .; rc=$?; rm -f .sbx_fault_tmp.py; exit $rc",
      "expect_exit": 1,
      "expect_output_contains": "NON_STDLIB_PIP_IMPORT"
    }
  ]
}
```

> **Note on Isolated `/tmp` inside Tier-1 Linux `bwrap`**: Because `bwrap` mounts a fresh ephemeral `--tmpfs /tmp` per command invocation, any file created by `setup_cmd` for `validator_cmd` to inspect must be written to a relative path inside the CoW workspace (e.g., `.sbx_fault_tmp.py`), not `/tmp/`.
