---
name: teach-me
description: >-
  Use this skill whenever the user invokes `/teach-me` (e.g., `/teach-me about
  "<Subject X>" impact on "<Subject Y>"`) or requests an on-the-fly engineering
  or technical explanation across mechanical/CAD, electrical/PCBs/motors,
  firmware/MCUs/Klipper, structured cabling/RF, or software systems. Executes
  inside a throw-away subagent to prevent active context contamination, writes a
  verified `Brief+` lesson (with whole-word smart slugging, first-principles
  mental model, relational impact vector, and 1-2 active context overlap
  examples) to the non-consumed `<study_briefs_root>/` directory adjacent to
  `<memory_root>/`, verifies claims via `teach_brief.py` and `verify_claims.py`,
  and returns a visually distinct Solid-Line Datasheet Card (`┏━━ 🎓 TEACH-ME
  // BRIEF+ ... ━━┓`) to the active window.
---

# Universal Engineering & Technical Learning Engine (`teach-me`)

Turns on-the-fly engineering questions (`/teach-me about "<Subject X>" impact on "<Subject Y>"`) into truth-verified **`Brief+`** briefs across mechanical/CAD, electrical/PCBs/motors, firmware/Klipper, cabling/RF, and software systems with **zero main-window research bloat**.

---

## 1. Pre-Flight Foundation Checks

1. **Mandatory Throw-Away Subagent Isolation & `2`-Call Async Lifecycle (`Zero Primary-Thread Context Spillage`)**:
   - **Strict Containment Rule**: When invoked from an active engineering session, the Primary Thread **must never** draft `Brief+` files, read `<Entity>_Directory.md` / repo docs, run `teach_brief.py --verify`, or execute exploratory CAD/`grep` calls in the main window. Execute authoring steps directly **only** inside the delegated `teach-me` throw-away subagent.
   - **Call 1 — Pre-Dispatch Cold-Start Resolver, `0600` Seed Pack & Complexity Router (`MEMORY_SDK_V1`)**: Run a single Primary-Thread CLI pre-flight (`0` memory/lesson prose dumped to main stdout):
     `python3 <HOMUNCULUS_ROOT>/skills/teach-me/scripts/teach_brief.py --context-seed --routing-only [--project <Project>] --subject "<X>" --impact-on "<Y>" --query "<full_prompt>" [--thread-context "<[USER_TURN_N]: verbatim_user_quotes>"] --json`
     - **Cold-Start Ambiguity Gate (`Ask Before Heuristics`)**: Auto-binds exact project stems, `aliases:`, or unique `>= 5`-char leading identifiers within one entity; if `status == "AMBIGUOUS_PROJECT_CANDIDATES"` (partial/trailing noun or multi-project/multi-entity match), **halt immediately** and ask the user in `1` line before dispatching (`0` silent assumptions).
     - **Model Floor (`Routing = max(Trigger_Floor, User_Inline_Tag)`)**: Routes coupled physics/`[CALC]` math, CAD/firmware/AST telemetry (`_Hardware.md`, `_Software.md`, `.step`/`.stl`, `.cfg`, `.py`), cross-repo/trade-offs, or `[deep]` to **`gemini-4-hydrogen-xhigh`** (`[deep]` base, `opus`, or **`gemini-4-neon-high`** / **`gemini-4-carbon-high`** on explicit `[neon]`/`[carbon]`/`[frontier]`); routes single-doc conceptual overviews to **`gemini-4-hydrogen-high`** (`[fast]`, `sonnet`); **`gemini-4-hydrogen-low`** / `'flash_lite'` / `'haiku'` fails closed with `BANNED_LITE_MODEL_TIER` (never pass `'flash'` — sunsetting `3.8`).
   - **Clean Async Handoff**: Emit a 1-line `[DISPATCH]` banner in the **same** turn as dispatch (`swarm(model=...)` or `agy -p --model ...` when parent differs from target Hydrogen tier; `invoke_subagent(TypeName="self", Model="inherit")` only when active parent matches target Hydrogen tier), passing `project`, `entity`, `compartment`, `seed_pack_path`, `1–3` `authoritative_sources`, verbatim `--thread-context`, and `--require-depth --model-tier <gemini-4-hydrogen-high|gemini-4-hydrogen-xhigh|gemini-4-neon-high|gemini-4-carbon-high>` per [`references/brief_authoring_playbook.md`](references/brief_authoring_playbook.md); close the turn with a 1-sentence standby acknowledgment and **zero** extra tool calls while awaiting wakeup.
2. **Non-Consumed Quarantine & External-Science Promotion Firewall (`<study_briefs_root>/`)**:
   - Store unpromoted briefs exclusively inside workspace `<study_briefs_root>/` (`<memory_root.parent>/study_briefs/`, never `~/.gemini/.../brain/<parent-uuid>/scratch/`, which per-agent sandboxes isolate), excluded from `sync_memory.py`, IDE ignore lists, and `verify_claims.py --sources` (`STUDY_BRIEF_SOURCE_REJECTED`) until explicit `--promote` via [`scripts/memory_gateway.py`](../../scripts/memory_gateway.py) (`require_depth=True`, `fail_on_tbd=True`, and mandatory `--ack-external-refs` across **all** `--target` surfaces whenever `external_references` is non-empty).

---

## 2. Step-by-Step Execution Procedures

1. **Subagent Execution (`Mode A` Fast-Path Create / `Mode B` Promote)**: Batch `read_file` on [`references/brief_authoring_playbook.md`](references/brief_authoring_playbook.md), `seed_pack_path` (trusted local `recalled_guardrails`, `architecture`, `telemetry`, and `thread_context_verbatim`), and **all** `--sources` files in a single parallel Turn-1 batch. When external physics/datasheet facts unrecorded locally are needed, run `teach_brief.py --redact-query "<q>"` before `search_web`, declare `external_references:` in frontmatter + `[EXTERNAL SCIENCE]` in Sections 1–2, then write the `Brief+` and run [`scripts/teach_brief.py`](scripts/teach_brief.py) `--verify --auto-slug --require-depth` (`1` shell call local; `<= 2` shell calls with `--redact-query`).
2. **Call 2 — Post-Wakeup Containment Attestation & Verbatim Card Relay (`Verification Gate`)**: On subagent wakeup, run `python3 <HOMUNCULUS_ROOT>/skills/teach-me/scripts/teach_brief.py --attest-subagent <conversation_id> --brief <brief_path>` to deterministically verify read-only workspace containment, outbound `search_web` redaction, `external_references` honesty, and `VRF-<12hex>`. Once `[ATTEST: PASS]` prints, relay the `TEACH-ME CHAT CARD TEMPLATE` **verbatim** as live Markdown (**never** wrap in ```` ```markdown ```` fences and never flatten `┏━━ ... ━━┓` / `▸` / `↳` / `┗━━ ... ━━┛`).

---

## 3. Stop & Escalation Conditions

1. **Ambiguous Cold-Start, Subagent Containment Breach, or Evasion**: Halt on `AMBIGUOUS_PROJECT_CANDIDATES`, `[ATTEST: BLOCKED]` (`FORBIDDEN_WRITE_OUTSIDE_STUDY_BRIEFS`, `FORBIDDEN_SUBAGENT_SHELL_COMMAND`, `UNREDACTED_WEB_SEARCH_LEAK`, `UNDECLARED_EXTERNAL_WEB_USAGE`), validator snooping, or `THEORY_ZONE_EVASION_BLOCKED`.
2. **Verification, Negative-Hallucination, or Promotion Failure**: Halt if `teach_brief.py --verify` or `--promote` reports unbacked claims, `[CALC]` math mismatches, `NEGATIVE_HALLUCINATION_OMISSION` (dropped user thread parameters), `FALSE_TBD_KNOWN_IN_SOURCE` (lazy `[TBD]` on known source specs), `UNACKNOWLEDGED_EXTERNAL_REFERENCES` (missing `--ack-external-refs`), or unresolved `[TBD]`s during `--promote`.
