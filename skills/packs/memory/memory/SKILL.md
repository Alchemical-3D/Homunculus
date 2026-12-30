---
name: memory
description: Obsidian-native atomic Markdown memory with Nomic+FTS5 recall, reconsolidation, file-path preflight, approval-gated distillation, onboarding, and git-drift handoffs.
---

# Homunculus Memory Pack

Use `homunculus_memory` (`kickstart`, `recall`, `remember`, `update`, `handoff`, `distill`) + `scripts/memory_admin.py` (in this skill dir).

## 1. Kickstart, Preflight Recall & `global`
- **Start (`kickstart`):** Call `homunculus_memory(action="kickstart", project="<proj>")` (omit `repo_path` unless overriding `_project.md`) for `repo_path`, latest handoff, git drift, `pinned` invariants, `unpinned_active_count`, `reference_count`, `staged_count`. Treat `stale_handoff_refs` as retired.
- **Preflight (`recall`):** Pass `file_path="<target>"` to boost linked traps via Nomic+FTS5 RRF. Distilled `references/` are included (`include_references=True`) and capped behind `memories/` (`<= 2` hits, `<= 35%` budget).
- **Shared (`global`):** Use `project="global"` (`entity: shared`) for OS/toolchain/cross-project notes. Unscoped `recall` returns `global/` only; project `recall` searches project + `global/`. Never cross-link private entities.

## 2. Project Onboarding (`/memory onboard <proj> [repo]`)
1. **Confirm boundaries (never guess):** Confirm `project`, `entity`, `compartment` (`private`/`public`/`cleanroom`), and `repo_path`.
2. **Init hub:** `python3 -B <installed_root>/skills/memory/scripts/memory_admin.py init-project <proj> --entity <ent> --compartment <comp> --repo-path <repo>`.
3. **Confirm:** Read repo foundations, preview 2–5 lessons via `remember(..., dry_run=True)` + `handoff(..., dry_run=True)`, then write after approval.

## 3. Surprisal Gating (`remember` / `update`)
Save only costly lessons (`type`: `trap`/`decision`/`invariant`/`pattern`; `status="pinned"` sparingly). Preview via `remember(..., dry_run=True)`:
- `>= 0.80` (**advisory**): Prefer `update(id="MEM-...")` if refining the same rule.
- `>= 0.86` (**conflict gate**): Blocked until `supersedes="MEM-..."` (retires prior YAML `status: superseded`) or `force_new=True`.

## 4. Document Distillation (`/distill` -> `references/`)
1. Extract text, `source_file`, and `source_sha256` via `memory_admin.py extract <file> [--pages ...]` (or host reader if `host_multimodal_required`). Prefer one sheet per source; cite `source_file` (no workstation home paths in `public`/`cleanroom`).
2. Draft concise Markdown with `[p. N]`/`#L` anchors and `## References`, preserving prerequisites, placeholder/pin warnings, `[TBD]` conflicts, and destructive traps; preview via `distill(..., dry_run=True)` (default).
3. **Warning-First Review:** Check Python `warnings`, `section_conflicts`, AND domain safety (electrical/chemical/mechanical/security) even when Python warnings are empty. Clean -> draft + approval prompt. Flagged -> bold `⚠` callout pinned to section/`MEM-*` ID; wait for approval/revision/drop before `distill(..., dry_run=False)` (`distill` writes `REF-`, never supersedes `MEM-`).

## 5. Handoff & Quarantined Staging (`/handoff`)
1. If `staged_count > 0`, inspect top 1–3 items via `memory_admin.py staged --project <proj>` (invisible to `recall`). Route transient `vrf_receipt` items to `handoff(vrf_receipt=...)` instead of `remember`.
2. Preview 1–3 deltas via `remember(..., type=..., dry_run=True)` (`⚠` review) + `handoff(..., dry_run=True)`.
3. Confirm once before writing or clearing (`staged --project <proj> --clear`); never mutate vault Markdown silently.

## 6. CLI & Pi Shortcuts
- **`memory_admin.py`:** `init` · `init-project` · `status --json` · `audit` · `rebuild-index` · `extract <file>` · `staged --project <p> [--clear]`
- **Pi:** `/kickstart` · `/remember` · `/handoff` · `/distill` · `/memory <status|audit|rebuild-index|init-project|onboard>`
