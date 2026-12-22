---
name: memory
description: Obsidian-native atomic Markdown engineering memory with Nomic+FTS5 hybrid recall, surprisal-gated reconsolidation, file-path preflight, project onboarding, and git-drift handoffs.
---

# Homunculus Memory Pack

Use `homunculus_memory` (`kickstart`, `recall`, `remember`, `update`, `handoff`) plus `scripts/memory_admin.py` (bundled in this skill directory) to manage project memory end-to-end without an exterior terminal.

## 1. Session Kickstart & Preflight Recall
- **Start of work (`kickstart`):** Call `homunculus_memory(action="kickstart", project="<proj>", repo_path="<repo>")` to load the latest handoff, live git drift commits since its `HEAD SHA`, and live `pinned` invariants. Treat `stale_handoff_refs` as retired—never revive superseded notes.
- **Before risky edits (`recall` + `file_path`):** Call `homunculus_memory(action="recall", query="<topic>", project="<proj>", file_path="<target_file>")`. Passing `file_path` boosts linked notes automatically (preflight + hybrid Nomic/FTS5 RRF in one call).
- **Entity Isolation:** Always pass `project` (or `entity`). Unscoped calls return `entity: shared` only; never cross-link private entities.

## 2. Onboarding a New Project (Self-Managed)
When asked to onboard a new project (or via `/memory onboard <proj> [repo_path]`):
1. **Confirm boundaries first (never guess):** Ask/confirm `project` key, `entity`, `compartment` (`private` | `public` | `cleanroom`), and `repo_path`.
2. **Initialize `_project.md`:** Run this skill's self-bootstrapping admin CLI (auto-resolves installed runtime & bound vault—no manual `PYTHONPATH` needed):
   `python3 -B <this_skill_dir>/scripts/memory_admin.py init-project <proj> --entity <ent> --compartment <comp> --repo-path <repo>`
3. **Inspect foundations:** Read key project sources (README, build/test manifests, hardware/architecture configs, current git `HEAD`).
4. **Stage & confirm:** Preview 2–5 high-surprisal initial memories (`invariant` / `decision` / `trap`) with `remember(..., dry_run=True)` and draft a baseline `handoff` anchored to current `HEAD SHA`. Ask for one-shot confirmation before writing.

## 3. Surprisal Gating & Reconsolidation (`remember` / `update`)
Save **only** non-obvious, costly-to-rediscover lessons: `trap`, `decision`, `invariant` (`status="pinned"` sparingly), or `pattern`. Skip routine logs or facts easily grepped from code.
- **Preview first:** `remember(..., dry_run=True)` surfaces Nomic matches without writing:
  - `>= 0.80` (**advisory**): Inspect match—prefer `update(id="MEM-...")` if it covers the same rule.
  - `>= 0.86` (**conflict gate**): Direct writes block automatically; pass `supersedes="MEM-..."` (atomically sets prior YAML `status: superseded` + `superseded_by`) or `force_new=True` if genuinely distinct.
- **In-place maintenance:** Use `update(id, ...)` to edit body/files/tags or pin/archive (`status` stays strictly in YAML frontmatter). Never store secrets, tokens, `.env` values, or credential file paths.

## 4. Session Handoff (Reflect + Confirm)
Before ending a session or compacting long context:
1. Distill 1–3 high-surprisal deltas and preview each via `remember(..., dry_run=True)`.
2. Draft `handoff(project, summary, next_steps, repo_path, vrf_receipt?)` (captures live `HEAD SHA` + dirty tree automatically).
3. Ask for one-shot confirmation before writing; never mutate the vault silently during hooks/compaction.

## 5. Self-Managed Admin Commands
Run via `python3 -B <this_skill_dir>/scripts/memory_admin.py <cmd>` (or Pi `/memory <cmd>`):
`init <vault>` · `init-project <proj> --entity <ent> [--compartment ...] [--repo-path ...]` · `status --json` · `audit` · `rebuild-index`
