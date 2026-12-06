---
name: session-handoff
description: Manual end-of-session Markdown handoff authoring (verified via homunculus_verify and saved to dated files under <memory_root>/Handoffs/<Project>/) and Turn-1 Kickstart resume, dated forking, and stale-project interim-drift reconciliation.
---

# Session Handoff & Kickstart (`session-handoff`)

Owns **session-boundary continuity** across days or months. Handoffs are **manually invoked by the user** (never auto-hooked) and stored as dated, Git-tracked Markdown files under `<memory_root>/Handoffs/<Project>/YYYY-MM-DD_HHMM_<slug>.md` (excluded from FTS5/Nomic recall so old handoffs never pollute active memory, while moving automatically with `<memory_root>/` backups).

## 1. End-of-Session Manual Handoff (`handoff`)
Activate **only** when the user explicitly requests a session handoff or session wrap-up:
1. **Inspect Live State:** Check `git status --short` and `git rev-parse --short=12 HEAD` for the active project repository.
2. **Author a Context-Rich Markdown Handoff:** Compose a clean, deep-linked Markdown body (`body=...`) containing:
   - **Active Goal & Exact Stopping Point:** Where the session ended and why.
   - **Completed Work & Protected Fixes:** Exact file/line anchors (`` `path/to/file.py#L10-L45` ``) so the next session never undoes load-bearing changes.
   - **Dead-Ends & Rejected Approaches:** What was ruled out this session so it is not repeated.
   - **Embedded Memory Anchors:** Explicit IDs & note stems (`LL-*`, `PRIN-*`, `INV:*`, `PB-*`, `[[Project_Software]]`) so future Kickstarts can detect interim changes when the project goes stale.
   - **Verification Receipts:** Exact test counts, `SBX-...`, and `VRF-...` receipts collected during the session.
   - **Next-Session Entry Point:** Concrete ordered next steps (never fake passes).
   - **Open Questions / Unverified Notes:** Mark genuinely unknown values `[TBD: <missing>]` or wrap speculative brainstorms inside `<!-- QUARANTINE-ZONE:START --> ... <!-- QUARANTINE-ZONE:END -->`.
3. **Save Dated Handoff:** Call `homunculus_memory(action="handoff", project="<Project>", title="<short topic>", summary="<1-line recap>", body="<full Markdown>", head_sha="<short_sha>")` — or pass `body_file="<path/to/draft.md>"` (parity with CLI `--body-file`) to ingest a verified Markdown draft straight from disk without re-emitting its full body inline.
   - Writes `<memory_root>/Handoffs/<Project>/YYYY-MM-DD_HHMM_<slug>.md` verbatim, auto-extracts embedded `memory_anchors` & `referenced_files`, and updates the hub's `<!-- SESSION-HANDOFF:START/END -->` pointer + frontmatter `repo_head_sha` & `last_synced`.
4. **Verify Prior to Closure (`homunculus_verify`):** Run `homunculus_verify(target="<handoff_file>", sources=[...])` against live workspace sources to verify cited numbers, SHAs, and `#L` anchors, then record the resulting `VRF-<12hex>` receipt in the handoff frontmatter (`vrf_receipt:`). Pair with `homunculus_memory(action="sync_tree", project="<Project>")` if repo layout changed.

## 2. Turn-1 Kickstart, Forking & Interim-Drift Check (`kickstart`)
Activate at the start of a fresh session on a project, or when the user asks to resume/fork from an earlier dated handoff:
1. **Browse Checkpoints (optional, for forking/rewinding):** Call `homunculus_memory(action="list_handoffs", project="<Project>")` to list available dated handoffs (newest first).
2. **Load Kickstart Packet:** Call `homunculus_memory(action="kickstart", project="<Project>", handoff_file="<optional earlier file or slug>", query="<optional topic>", target_file="<optional file to edit>")`.
   - Loads the **full untruncated Markdown handoff** (most recent by default, or the requested earlier file; falls back cleanly to legacy inline `SESSION-HANDOFF` if no dated file exists yet).
3. **Reconcile Interim Changes (`interim_changes`):** Inspect and report any drift detected while the project was stale:
   - `git`: `VERIFIED_MATCH` vs. `DRIFT_DETECTED` (`commits_since_handoff`, `recent_commits`, `dirty_files_count`).
   - `changed_or_missing_anchors`: embedded memory IDs (`LL-*`, `PRIN-*`, `INV:*`) that were later `archived`, renamed, or deleted.
   - `new_memories_since_handoff`: lessons/principles added strictly after the handoff date.
   - `modified_referenced_files` / `missing_referenced_files`: cited code/doc files changed or removed since the handoff SHA.
4. **Check Complete Pinned Manifest (`pinned_index`):** Review `pinned_index` (lists every pinned invariant/law with `included_full` / `truncated` flags so nothing is silently dropped) and call `project-memory` (`preflight` / `recall`) or follow `#L` deep links on demand for today's focus.
