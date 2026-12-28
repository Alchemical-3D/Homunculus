---
name: pre-commit-gate
description: Batched pre-commit and pre-push release checklist across managed engineering repositories (sandbox clearance, claim receipts, data boundary, and portability).
---

# Pre-Commit & Release Gate (`homunculus_audit`)

Activate **once** prior to `git commit` / `git push` or at end-of-task wrap-up so derived updates and audits execute cleanly in one batch rather than on every intermediate edit.

## Ordered Release Sequence (`X -> Y -> Z`)
1. **Stage X — Sandbox & Optional Second-Eyes:**
   - **Sandbox Clearance:** Verify every modified parser, validator, data-mutating script, rule, or skill has a passing `homunculus_sandbox` (`SBX-*`) dry-run on the current diff (`Live Host Mutations: 0`).
   - **Optional Local Sidecar Second-Eyes:** If an active local sidecar plugin is online, run its diff review in parallel and collect findings before `git commit`.
2. **Stage Y — Optional Pack Derived Assets (if `studio` pack is installed & visuals/docs changed):**
   - Run `homunculus_audit(mode="repo_docs", repo="<repo>")` and any deferred diagram renders once.
3. **Stage Z — Fail-Closed Safety, Portability & Truth Gates:**
   - **Data Boundary & Credentials:** `homunculus_audit(mode="boundary_staged", repo="<repo>")` (or `boundary_worktree`). Halt on any secret or compartment violation.
   - **Portability (public/cleanroom repos):** `homunculus_audit(mode="portability", repo="<repo>")` (`0` hardcoded user paths or non-stdlib imports).
   - **Claim Verification (authored/modified docs):** `homunculus_verify(target="<doc.md>", sources=[...])` -> `VRF-<12hex>` receipt.
4. **Push Gate:** Follow `AGENTS.md`—require explicit current-turn confirmation before `git push` or remote mutations.
