---
name: memory
description: Obsidian-native atomic Markdown engineering memory with Nomic+FTS5 hybrid recall, surprisal-gated reconsolidation, file-path preflight, project onboarding, and git-drift handoffs.
---

# Homunculus Memory Pack

Use `homunculus_memory` (`kickstart`, `recall`, `remember`, `update`, `handoff`) plus `scripts/memory_admin.py` (in this skill dir) to manage project and workstation memory end-to-end.

## 1. Kickstart, Preflight Recall & Workstation Notes (`global`)
- **Start of work (`kickstart`):** Call `homunculus_memory(action="kickstart", project="<proj>")` (omit `repo_path` unless overriding `_project.md`) for canonical `repo_path`, latest handoff, live git drift, `pinned` invariants, and `unpinned_active_count`. Treat `stale_handoff_refs` as retired.
- **Before risky edits (`recall` + `file_path`):** Pass `file_path="<target_file>"` to boost linked notes automatically (preflight + hybrid Nomic/FTS5 RRF in one call).
- **Workstation / Non-Project Notes:** For OS, workstation, toolchain, or cross-project lessons (or outside any initialized project), use `project="global"` (`entity: shared`). Unscoped `recall` returns `global/` only; project `recall` searches both the project and `global/`. Never cross-link private entities.

## 2. Onboarding a New Project (Self-Managed)
When asked to onboard a project (or via `/memory onboard <proj> [repo_path]`):
1. **Confirm boundaries first (never guess):** Confirm `project`, `entity` (isolation slug: brand/`personal`/client), `compartment` (`private` / `public` / `cleanroom`), and `repo_path` with a 1-line explanation of `entity`/`compartment`.
2. **Initialize `_project.md`:** Run this skill's self-bootstrapping CLI (no `PYTHONPATH` needed):
   `python3 -B <installed_root>/skills/memory/scripts/memory_admin.py init-project <proj> --entity <ent> --compartment <comp> --repo-path <repo>`
3. **Inspect foundations:** Read key project sources (README, build/test manifests, configs, current git `HEAD`).
4. **Stage & confirm:** Preview 2–5 high-surprisal memories (`invariant` / `decision` / `trap`) with `remember(..., dry_run=True)` and draft a baseline `handoff` anchored to `HEAD SHA`. Confirm once before writing.

## 3. Surprisal Gating & Reconsolidation (`remember` / `update`)
Save **only** non-obvious, costly-to-rediscover lessons: `trap`, `decision`, `invariant` (`status="pinned"` sparingly), or `pattern`. Skip routine logs or facts easily grepped from code.
- **Preview first:** `remember(..., dry_run=True)` surfaces Nomic matches without writing:
  - `>= 0.80` (**advisory**): Inspect match—prefer `update(id="MEM-...")` if it covers the same rule.
  - `>= 0.86` (**conflict gate**): Direct writes block automatically; pass `supersedes="MEM-..."` (atomically sets prior YAML `status: superseded` + `superseded_by`) or `force_new=True` if genuinely distinct.
- **In-place edits:** Use `update(id, ...)` to edit body/files/tags or pin/archive (`status` stays strictly in YAML frontmatter; enforce `AGENTS.md` zero-secret rules).

## 4. Session Handoff (Reflect + Confirm)
Before ending a session or compacting long context:
1. Distill 1–3 high-surprisal deltas and preview each via `remember(..., dry_run=True)`.
2. Draft `handoff(project, summary, next_steps, repo_path, vrf_receipt?)` (captures live `HEAD SHA` + dirty tree).
3. Ask for one-shot confirmation before writing; never mutate the vault silently during hooks/compaction.

## 5. Admin CLI & Pi Slash Commands
- **Script (`python3 -B <installed_root>/skills/memory/scripts/memory_admin.py <cmd>`):** `init <vault>` · `init-project <proj> --entity <ent> [--compartment ...] [--repo-path ...]` · `status --json` · `audit` · `rebuild-index`
- **Pi `/memory <cmd>`:** `status` · `audit` · `rebuild-index` · `init-project ...` · `onboard <proj> [repo_path]` *(run `init <vault>` via script)*
