---
name: project-memory
description: Dynamic Markdown-first FTS5 (+ opt-in local embeddings) engineering memory, Turn-1 kickoff, pre-edit radar, lesson curation, principle promotion, and non-blocking vault hygiene.
---

# Project Memory & Hygiene (`homunculus_memory`)

`<memory_root>/` is **100% writable, human-editable Markdown** backed by Git and a disposable SQLite FTS5 cache (`.cache/memory_fts.db`). There are no read-only locks on memory files—curate, edit, or archive stale/poisoning memories freely at any time.

## 1. Turn-1 & Mid-Session Routing
- **Session Resume & Wrap-Up (`session-handoff`):** Delegate Turn-1 `kickstart` (resume/fork/drift-check) and manual end-of-session `handoff` authoring to the dedicated `session-handoff` skill.
- **Read-Only Portfolio Triage:** Batch-read `.homunculus.json`, `Directory/Directory_Index.md`, and `Tasks/<Entity>_Tasks.md` in one parallel read pass.
- **Pre-Edit Radar:** Before modifying a critical module, call `homunculus_memory(action="preflight", project="<Project>", target_file="<path>")` to surface `pinned` `SUBSYSTEM-INVARIANTS` and file-bound traps.

## 2. 3-State Gravity Model
- **`pinned`**: Always surfaced for matching project/file/profile (`SUBSYSTEM-INVARIANTS`, critical laws, `Profile/Decision_Profile.md`).
- **`active`**: Ranked dynamically by FTS5 BM25 (+ opt-in local `/v1/embeddings` RRF when configured in `.homunculus.json`) weighted by archetype (`TRAP > DEAD-END > TRADE-OFF > WIN`) and file overlap.
- **`archived`**: `0.0x` default recall weight (immediately stops context poisoning); still searchable with `include_archived=True` and freely editable/deletable.

## 3. Recording, Curation & Hygiene
- **Record a Lesson:** `homunculus_memory(action="add", project="<Project>", title=..., symptom=..., root_cause=..., guardrail=..., archetype="TRAP|DEAD-END|TRADE-OFF|WIN", files=[...])`
- **Fix / Demote a Poisoning Memory:** `homunculus_memory(action="set_status", project="<Project>", lesson_id="<ID>", status="archived", reason="...")` — or edit/delete the Markdown directly in Obsidian/editor (FTS5 auto-reindexes in `< 5 ms` on the next call).
- **Promote Cleanroom Principle:** `homunculus_memory(action="promote_principle", title=..., context=..., rule=...)` (blocks project names and local user paths from entering shared `Principles/`).
- **Vault Hygiene & Tree Sync:** Call `action="sync_tree"` and `action="audit"` at milestone wrap-up or `pre-commit-gate` (use `session-handoff` for dated handoffs).
- **Entity Isolation & Quarantine:** Never cross-link distinct `entity:` scopes without explicit user approval; keep unverified notes inside `Projects/<Project>/Quarantine/` (`[QUARANTINED — DO NOT CITE AS FACT]`).
