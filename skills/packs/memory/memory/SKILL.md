---
name: memory
description: Obsidian-native atomic Markdown engineering memory with Nomic+FTS5 hybrid recall, surprisal-gated reconsolidation, file-path preflight, and git-drift session handoffs.
---

# Homunculus Memory Pack

Use `homunculus_memory` (5 actions: `kickstart`, `recall`, `remember`, `update`, `handoff`) to persist high-signal engineering lessons across sessions without vault bloat.

## 1. Session Kickstart & Preflight Recall
- **Start of work (`kickstart`):** Call `homunculus_memory(action="kickstart", project="<proj>", repo_path="<repo>")` to load the latest handoff, live git drift commits since its `HEAD SHA`, and live `pinned` invariants. Treat `stale_handoff_refs` as retired — never re-apply superseded notes.
- **Before risky edits (`recall` + `file_path`):** Call `homunculus_memory(action="recall", query="<topic>", project="<proj>", file_path="<target_file>")`. Passing `file_path` automatically boosts notes linked to that file or directory (preflight + hybrid Nomic/FTS5 RRF in one call).
- **Entity Isolation:** Always pass `project` (or `entity`). Unscoped calls return `entity: shared` notes only. Never copy or cross-link private entity notes into another entity.

## 2. Surprisal Gating (What Deserves a Note)
Write an atomic note **only** when a lesson is surprising, non-obvious, and costly to rediscover:
- **`trap`:** Root-cause bug, silent failure mode, hardware quirk, or toolchain gotcha.
- **`decision`:** Load-bearing architectural or mechanical trade-off and why alternatives were rejected.
- **`invariant`:** Hard constraint, pinout/tolerance lock, or safety rule (use `status="pinned"` sparingly).
- **`pattern`:** Reusable verified workflow or diagnostic sequence.

**Skip** routine progress logs, facts easily grepped from code, unverified guesses, or temporary scratch state.

## 3. Reconsolidation Before Writing (`remember` / `update`)
Every memory is one atomic Obsidian Markdown note (`status` lives strictly in YAML frontmatter, never appended to body prose):
1. **Preview first for proposed/batch captures:** Run `remember(..., dry_run=True)` to inspect Nomic similarity matches without mutating disk:
   - `>= 0.80` (**advisory**): Inspect the matching note — refine it via `update(id="MEM-...")` if it covers the same rule.
   - `>= 0.86` (**conflict gate**): Direct writes are blocked automatically to prevent contradictory duplicates. Resolve explicitly by passing `supersedes="MEM-..."` (atomically marks the prior note `status: superseded` + `superseded_by`) or `force_new=True` when genuinely distinct.
2. **In-place maintenance (`update`):** Edit body/files/tags, promote/demote `status` (`pinned | active | archived`) without duplicating notes.
3. **Zero-Secret Rule:** Never store keys, tokens, `.env` secrets, or credential file paths; the ingestion firewall rejects them fail-closed.

## 4. Session Handoff (Reflect + Confirm)
Before ending a substantial session or compacting long context:
1. Identify 1–3 high-surprisal deltas from the session.
2. Preview each with `remember(..., dry_run=True)` so the user sees any `>= 0.80` reconsolidation matches.
3. Ask for one-shot confirmation before writing memories and calling `handoff(project="<proj>", summary="...", next_steps=[...], repo_path="<repo>", vrf_receipt="VRF-...")` (captures live `HEAD SHA` + dirty tree automatically).
4. Never silently mutate the vault during compaction or hooks.

## 5. CLI Admin (Outside Agent Tool Loop)
Vault setup and maintenance run via `python3 -m homunculus memory <cmd>`:
- `init <vault_dir>` · `init-project <proj> --entity <ent> [--compartment private|public|cleanroom] [--repo-path <repo>]`
- `status` · `audit` · `rebuild-index` (`.cache/index.db` is 100% disposable)
