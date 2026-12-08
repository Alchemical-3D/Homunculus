---
name: pre-commit-gate
description: Batched pre-commit and pre-push release checklist across managed engineering repositories (memory sync, claim receipts, data boundary, and portability).
---

# Pre-Commit & Release Gate (`homunculus_audit`)

Activate **once** prior to `git commit` / `git push` or at end-of-task wrap-up so derived updates and audits execute cleanly in one batch rather than on every intermediate edit.

## Ordered Release Sequence (`X -> Y -> Z`)
1. **Stage X — Memory, Sandbox & Optional Local Sidecar Second-Eyes:**
   - **Optional Local Sidecar Second-Eyes:** If an active local sidecar plugin is online, launch its diff review in parallel at the start of Stage X and collect findings before `git commit`.
   - **Sandbox Clearance:** Verify no modified parser, validator, data-mutating script, rule, or skill remains parked at `[SANDBOX-PENDING]`.
   - `homunculus_memory(action="sync_tree", project="<Project>")` *(when `<memory_root>/` is active)*
   - If the user also requested a session wrap-up, invoke `session-handoff` (`action="handoff"` -> dated file in `Handoffs/<Project>/` + `homunculus_verify` closure check)
   - `homunculus_memory(action="audit")` (check for cross-entity links or cleanroom bleed across `Projects/` and `Handoffs/`)
2. **Stage Y — Optional Pack Derived Assets (if `studio` pack is installed & visuals/docs changed):**
   - Run `homunculus_audit(mode="repo_docs", repo="<repo>")` and any deferred diagram renders once.
3. **Stage Z — Fail-Closed Safety, Portability & Truth Gates:**
   - **Data Boundary & Credentials:** `homunculus_audit(mode="boundary_staged", repo="<repo>")` (or `boundary_worktree`). Halt immediately on any secret or compartment violation; `--no-verify` is strictly forbidden.
   - **Portability (public/cleanroom repos):** `homunculus_audit(mode="portability", repo="<repo>")` (`0` hardcoded user paths or non-stdlib imports).
   - **Claim Verification (modified specs/docs):** `homunculus_verify(target="<doc.md>", sources=[...])` -> `VRF-<12hex>` receipt.
4. **Explicit Push Gate:** Never run `git push` or mutate shared remotes without explicit confirmation in the current turn.
